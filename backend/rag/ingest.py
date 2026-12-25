"""Document ingestion pipeline: chunk, embed, store in vector + graph."""

from __future__ import annotations

import hashlib
import structlog

from backend.core.models import DocumentChunk
from backend.rag.embedder import EmbeddingService
from backend.rag.vector_store import VectorStore
from backend.rag.knowledge_graph import KnowledgeGraph

logger = structlog.get_logger(__name__)


class DocumentIngestor:
    """Ingests documents into the RAG pipeline.

    Steps:
    1. Split into chunks
    2. Generate embeddings
    3. Store in Qdrant vector store
    4. Extract entities and store in Neo4j
    """

    def __init__(
        self,
        embedder: EmbeddingService | None = None,
        vector_store: VectorStore | None = None,
        knowledge_graph: KnowledgeGraph | None = None,
        chunk_size: int = 512,
        chunk_overlap: int = 64,
    ) -> None:
        self.embedder = embedder or EmbeddingService()
        self.vector_store = vector_store or VectorStore()
        self.knowledge_graph = knowledge_graph or KnowledgeGraph()
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    async def ingest_text(
        self,
        text: str,
        source: str = "unknown",
        metadata: dict | None = None,
    ) -> int:
        """Ingest a text document. Returns number of chunks stored."""
        # 1. Chunk
        chunks = self._chunk_text(text, source, metadata or {})
        logger.info("chunked_document", source=source, chunks=len(chunks))

        if not chunks:
            return 0

        # 2. Embed
        texts = [c.content for c in chunks]
        embeddings = await self.embedder.embed_texts(texts)
        logger.info("embedded_chunks", count=len(embeddings))

        # 3. Store in vector store
        ids = [c.id for c in chunks]
        payloads = [
            {
                "content": c.content,
                "source": c.source,
                **c.metadata,
            }
            for c in chunks
        ]
        await self.vector_store.ensure_collection()
        await self.vector_store.upsert(ids, embeddings, payloads)
        logger.info("stored_vectors", count=len(ids))

        # 4. Extract and store entities in knowledge graph
        entity_count = 0
        try:
            entity_count = await self.knowledge_graph.extract_and_store(text[:5000], source=source)
        except Exception as e:
            logger.warning("graph_ingest_failed", error=str(e))

        logger.info("ingestion_complete", source=source, chunks=len(chunks), entities=entity_count)
        return len(chunks)

    async def ingest_file(self, file_path: str, metadata: dict | None = None) -> int:
        """Ingest a file from disk."""
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
        source = file_path.split("/")[-1]
        return await self.ingest_text(text, source=source, metadata=metadata)

    def _chunk_text(
        self,
        text: str,
        source: str,
        metadata: dict,
    ) -> list[DocumentChunk]:
        """Split text into overlapping chunks."""
        chunks: list[DocumentChunk] = []
        # Normalize whitespace
        text = " ".join(text.split())

        if len(text) <= self.chunk_size:
            content_hash = hashlib.md5(text.encode()).hexdigest()[:12]
            return [
                DocumentChunk(
                    id=f"{source}_{content_hash}",
                    content=text,
                    source=source,
                    metadata=metadata,
                )
            ]

        start = 0
        while start < len(text):
            end = start + self.chunk_size

            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence end within last 20% of chunk
                search_start = start + int(self.chunk_size * 0.8)
                for punct in [". ", "! ", "? ", "\n\n"]:
                    boundary = text.rfind(punct, search_start, end)
                    if boundary != -1:
                        end = boundary + len(punct)
                        break

            chunk_text = text[start:end].strip()
            if chunk_text:
                content_hash = hashlib.md5(chunk_text.encode()).hexdigest()[:12]
                chunks.append(
                    DocumentChunk(
                        id=f"{source}_{content_hash}_{start}",
                        content=chunk_text,
                        source=source,
                        metadata={**metadata, "chunk_index": len(chunks), "start_char": start},
                    )
                )

            start = end - self.chunk_overlap
            if start >= len(text):
                break

        return chunks
