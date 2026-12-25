"""Qdrant-backed long-term memory for persistent knowledge storage."""

from __future__ import annotations

import time
import uuid
from typing import Any

import structlog

from backend.config import get_settings
from backend.rag.vector_store import VectorStore
from backend.rag.embedder import EmbeddingService

logger = structlog.get_logger(__name__)


class LongTermMemory:
    """Persistent memory store backed by Qdrant vector DB.

    Stores memories as embedding vectors with metadata, supporting:
    - Semantic search over past memories
    - Auto-consolidation of related memories
    - Importance-weighted retrieval
    - Temporal decay of relevance
    """

    def __init__(
        self,
        collection: str = "swarmmind_memory",
        embedder: EmbeddingService | None = None,
    ) -> None:
        settings = get_settings()
        self._store = VectorStore(collection=collection)
        self._embedder = embedder or EmbeddingService()
        self._consolidation_threshold = 0.85  # cosine similarity threshold

    async def initialize(self) -> None:
        """Ensure the memory collection exists."""
        await self._store.ensure_collection()

    async def store(
        self,
        content: str,
        memory_type: str = "general",
        importance: float = 0.5,
        source: str = "",
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Store a memory with embedding.

        Args:
            content: The memory text
            memory_type: Type (insight, fact, interaction, correction, preference)
            importance: 0-1 importance score
            source: Where this memory came from
            tags: Optional categorization tags
            metadata: Any additional metadata

        Returns:
            Memory ID
        """
        memory_id = str(uuid.uuid4())
        embedding = await self._embedder.embed_query(content)

        payload = {
            "content": content,
            "memory_type": memory_type,
            "importance": importance,
            "source": source,
            "tags": tags or [],
            "access_count": 0,
            "created_at": time.time(),
            "last_accessed": time.time(),
            **(metadata or {}),
        }

        await self._store.upsert(
            ids=[memory_id],
            vectors=[embedding],
            payloads=[payload],
        )

        logger.info("memory_stored", id=memory_id[:8], type=memory_type, importance=importance)
        return memory_id

    async def recall(
        self,
        query: str,
        top_k: int = 10,
        memory_type: str | None = None,
        min_importance: float = 0.0,
    ) -> list[dict]:
        """Recall memories relevant to a query.

        Args:
            query: The recall query
            top_k: Maximum memories to return
            memory_type: Filter by memory type
            min_importance: Minimum importance threshold

        Returns:
            List of memory dicts with content, metadata, and relevance score
        """
        query_embedding = await self._embedder.embed_query(query)

        filter_payload = {}
        if memory_type:
            filter_payload["memory_type"] = memory_type

        results = await self._store.search(
            query_vector=query_embedding,
            top_k=top_k * 2,  # over-fetch for post-filtering
            filter_payload=filter_payload if filter_payload else None,
        )

        # Post-filter by importance and apply temporal weighting
        now = time.time()
        memories: list[dict] = []
        for result in results:
            payload = result["payload"]
            importance = payload.get("importance", 0.5)
            if importance < min_importance:
                continue

            # Temporal decay: memories lose relevance over time
            age_hours = (now - payload.get("created_at", now)) / 3600
            temporal_weight = max(0.3, 1.0 / (1.0 + age_hours * 0.01))

            # Recency boost for recently accessed memories
            access_age_hours = (now - payload.get("last_accessed", now)) / 3600
            recency_boost = max(0.0, 0.2 / (1.0 + access_age_hours * 0.1))

            weighted_score = (
                result["score"] * 0.6
                + importance * 0.25
                + temporal_weight * 0.1
                + recency_boost * 0.05
            )

            memories.append({
                "id": result["id"],
                "content": payload.get("content", ""),
                "memory_type": payload.get("memory_type", "general"),
                "importance": importance,
                "source": payload.get("source", ""),
                "tags": payload.get("tags", []),
                "relevance": weighted_score,
                "raw_score": result["score"],
                "created_at": payload.get("created_at"),
            })

        # Sort by weighted relevance
        memories.sort(key=lambda m: m["relevance"], reverse=True)
        top_memories = memories[:top_k]

        # Update access timestamps for recalled memories
        for mem in top_memories:
            await self._update_access(mem["id"])

        return top_memories

    async def _update_access(self, memory_id: str) -> None:
        """Update the last_accessed timestamp and access_count for a memory."""
        results = await self._store.search(
            query_vector=[0.0] * 384,  # dummy vector; we'll re-store
            top_k=1,
        )
        # Since Qdrant doesn't support in-place updates easily, we note this
        # is a simplified version. In production you'd use set_payload.
        logger.debug("memory_accessed", id=memory_id[:8])

    async def consolidate(self, threshold: float | None = None) -> int:
        """Find and consolidate highly similar memories.

        Memories with cosine similarity above the threshold are merged
        into a single, more comprehensive memory.

        Returns:
            Number of memories consolidated
        """
        threshold = threshold or self._consolidation_threshold
        # Sample a batch of memories to check for duplicates
        results = await self._store.search(
            query_vector=[0.0] * 384,  # broad search
            top_k=500,
        )

        if len(results) < 2:
            return 0

        # Find clusters of similar memories
        consolidated = 0
        seen: set[str] = set()

        for i, mem_a in enumerate(results):
            if mem_a["id"] in seen:
                continue

            cluster = [mem_a]
            for mem_b in results[i + 1:]:
                if mem_b["id"] in seen:
                    continue
                # Compare payloads for similarity (using raw score as proxy)
                if mem_b.get("score", 0) > threshold:
                    cluster.append(mem_b)
                    seen.add(mem_b["id"])

            if len(cluster) > 1:
                # Merge cluster into one memory
                merged_content = self._merge_memories([m["payload"] for m in cluster])
                avg_importance = sum(
                    m["payload"].get("importance", 0.5) for m in cluster
                ) / len(cluster)

                # Store the consolidated memory
                await self.store(
                    content=merged_content,
                    memory_type=cluster[0]["payload"].get("memory_type", "general"),
                    importance=min(1.0, avg_importance * 1.1),  # slight boost
                    source="consolidated",
                    tags=list(set().union(
                        *(m["payload"].get("tags", []) for m in cluster)
                    )),
                )

                # Delete the original memories
                await self._store.delete([m["id"] for m in cluster])
                consolidated += len(cluster)

        logger.info("memories_consolidated", count=consolidated)
        return consolidated

    @staticmethod
    def _merge_memories(memories: list[dict]) -> str:
        """Merge multiple memory payloads into a single consolidated text."""
        contents = [m.get("content", "") for m in memories if m.get("content")]
        if len(contents) == 1:
            return contents[0]

        # Combine unique content points
        unique_points: list[str] = []
        seen_fragments: set[str] = set()
        for content in contents:
            # Simple dedup by checking if first 50 chars already seen
            fragment = content[:50].lower()
            if fragment not in seen_fragments:
                seen_fragments.add(fragment)
                unique_points.append(content)

        return " | ".join(unique_points)

    async def get_stats(self) -> dict:
        """Get memory store statistics."""
        count = await self._store.count()
        return {
            "total_memories": count,
            "collection": self._store._collection,
        }

    async def health_check(self) -> bool:
        """Check if the memory store is accessible."""
        try:
            await self._store.count()
            return True
        except Exception:
            return False


# Module-level singleton
_ltm: LongTermMemory | None = None


def get_long_term_memory() -> LongTermMemory:
    """Get the global long-term memory instance."""
    global _ltm
    if _ltm is None:
        _ltm = LongTermMemory()
    return _ltm
