"""Hybrid retrieval pipeline combining vector search and knowledge graph."""

from __future__ import annotations

import structlog

from backend.core.models import DocumentChunk, RetrievalResult
from backend.rag.embedder import EmbeddingService
from backend.rag.vector_store import VectorStore
from backend.rag.knowledge_graph import KnowledgeGraph

logger = structlog.get_logger(__name__)


class HybridRetriever:
    """Combines vector similarity search with knowledge graph traversal.

    Pipeline:
    1. Embed the query
    2. Vector search in Qdrant
    3. Knowledge graph search in Neo4j
    4. Merge and deduplicate results
    5. Return ranked chunks
    """

    def __init__(
        self,
        embedder: EmbeddingService | None = None,
        vector_store: VectorStore | None = None,
        knowledge_graph: KnowledgeGraph | None = None,
    ) -> None:
        self.embedder = embedder or EmbeddingService()
        self.vector_store = vector_store or VectorStore()
        self.knowledge_graph = knowledge_graph or KnowledgeGraph()

    async def retrieve(
        self,
        query: str,
        top_k: int = 10,
        vector_weight: float = 0.7,
        graph_weight: float = 0.3,
    ) -> RetrievalResult:
        """Perform hybrid retrieval across vector store and knowledge graph."""
        # 1. Embed query
        query_embedding = await self.embedder.embed_query(query)

        # 2. Vector search
        vector_results = await self.vector_store.search(
            query_vector=query_embedding,
            top_k=top_k * 2,  # over-fetch for merging
        )
        logger.info("vector_search", results=len(vector_results))

        # 3. Knowledge graph search
        graph_results: list[dict] = []
        graph_context: list[dict] = []
        try:
            # Extract key terms from query for graph search
            key_terms = self._extract_key_terms(query)
            for term in key_terms[:3]:
                entities = await self.knowledge_graph.search_entities(term, limit=5)
                for entity in entities:
                    context = await self.knowledge_graph.get_entity_context(entity["name"], depth=1)
                    if context:
                        graph_results.extend(context)
                        graph_context.append({
                            "entity": entity["name"],
                            "type": entity.get("type", "unknown"),
                            "neighbors": context[0].get("neighbors", []) if context else [],
                        })
            logger.info("graph_search", results=len(graph_results))
        except Exception as e:
            logger.warning("graph_search_failed", error=str(e))

        # 4. Merge results
        chunks: list[DocumentChunk] = []
        scores: list[float] = []
        seen_contents: set[str] = set()

        # Add vector results
        for vr in vector_results:
            content = vr["payload"].get("content", "")
            if content and content not in seen_contents:
                seen_contents.add(content)
                chunk = DocumentChunk(
                    id=vr["id"],
                    content=content,
                    source=vr["payload"].get("source", ""),
                    metadata=vr["payload"],
                )
                chunks.append(chunk)
                scores.append(vr["score"] * vector_weight)

        # Add graph-derived context
        for gr in graph_results:
            entity_name = gr.get("entity", "")
            neighbors = gr.get("neighbors", [])
            if neighbors:
                neighbor_info = ", ".join(
                    f"{n['name']} ({n.get('type', 'unknown')})" for n in neighbors[:5]
                )
                content = f"Entity: {entity_name}. Related: {neighbor_info}"
                if content not in seen_contents:
                    seen_contents.add(content)
                    chunk = DocumentChunk(
                        content=content,
                        source="knowledge_graph",
                        metadata={"type": "graph_context", "entity": entity_name},
                    )
                    chunks.append(chunk)
                    scores.append(graph_weight * 0.8)  # base graph score

        # Sort by score
        if chunks:
            paired = sorted(zip(scores, chunks), key=lambda x: x[0], reverse=True)
            scores, chunks = zip(*paired)
            chunks, scores = list(chunks)[:top_k], list(scores)[:top_k]

        return RetrievalResult(
            chunks=chunks,
            scores=scores,
            query_embedding=query_embedding,
            graph_context=graph_context,
        )

    @staticmethod
    def _extract_key_terms(query: str) -> list[str]:
        """Extract key terms from a query for graph lookup."""
        import re
        # Remove common stop words and extract meaningful terms
        stop_words = {
            "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
            "have", "has", "had", "do", "does", "did", "will", "would", "shall",
            "should", "may", "might", "must", "can", "could", "of", "in", "to",
            "for", "with", "on", "at", "from", "by", "about", "as", "into",
            "through", "during", "before", "after", "above", "below", "between",
            "what", "which", "who", "whom", "this", "that", "these", "those",
            "i", "me", "my", "we", "our", "you", "your", "he", "him", "his",
            "she", "her", "it", "its", "they", "them", "their", "and", "but",
            "or", "nor", "not", "so", "yet", "both", "either", "neither",
            "each", "every", "all", "any", "few", "more", "most", "other",
            "some", "such", "no", "only", "own", "same", "than", "too", "very",
        }
        words = re.findall(r'\b[a-zA-Z]{3,}\b', query)
        key_terms = [w for w in words if w.lower() not in stop_words]
        # Also extract capitalized phrases (potential proper nouns)
        proper_nouns = re.findall(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b', query)
        return list(dict.fromkeys(proper_nouns + key_terms))  # dedupe, preserve order
