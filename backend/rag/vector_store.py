"""Qdrant vector store client wrapper."""

from __future__ import annotations

import uuid

import structlog
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from backend.config import get_settings

logger = structlog.get_logger(__name__)


def point_id(name: str) -> str:
    """Qdrant accepts only UUIDs as text IDs. The same name always gives the same UUID."""
    try:
        return str(uuid.UUID(name))
    except ValueError:
        return str(uuid.uuid5(uuid.NAMESPACE_URL, name))


class VectorStore:
    """Qdrant-backed vector store for document embeddings."""

    def __init__(self, collection: str | None = None) -> None:
        settings = get_settings()
        self._host = settings.qdrant_host
        self._port = settings.qdrant_port
        self._collection = collection or settings.qdrant_collection
        self._dimension = settings.embedding_dimension
        self._client: QdrantClient | None = None

    def _get_client(self) -> QdrantClient:
        if self._client is None:
            self._client = QdrantClient(host=self._host, port=self._port, timeout=30)
        return self._client

    async def ensure_collection(self) -> None:
        """Create the collection if it doesn't exist."""
        import asyncio
        client = self._get_client()
        loop = asyncio.get_event_loop()

        def _ensure() -> None:
            collections = [c.name for c in client.get_collections().collections]
            if self._collection not in collections:
                client.create_collection(
                    collection_name=self._collection,
                    vectors_config=VectorParams(size=self._dimension, distance=Distance.COSINE),
                )
                logger.info("created_collection", collection=self._collection)
            else:
                logger.debug("collection_exists", collection=self._collection)

        await loop.run_in_executor(None, _ensure)

    async def upsert(
        self,
        ids: list[str],
        vectors: list[list[float]],
        payloads: list[dict],
    ) -> None:
        """Insert or update points in the collection."""
        import asyncio
        client = self._get_client()
        points = [
            PointStruct(id=point_id(id_), vector=vector, payload=payload)
            for id_, vector, payload in zip(ids, vectors, payloads)
        ]

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: client.upsert(collection_name=self._collection, points=points),
        )
        logger.info("upserted_points", count=len(points), collection=self._collection)

    async def search(
        self,
        query_vector: list[float],
        top_k: int = 10,
        score_threshold: float = 0.0,
        filter_payload: dict | None = None,
    ) -> list[dict]:
        """Search for similar vectors."""
        import asyncio
        client = self._get_client()

        from qdrant_client.models import Filter, FieldCondition, MatchValue

        query_filter = None
        if filter_payload:
            conditions = [
                FieldCondition(key=k, match=MatchValue(value=v))
                for k, v in filter_payload.items()
            ]
            query_filter = Filter(must=conditions)

        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(
            None,
            lambda: client.query_points(
                collection_name=self._collection,
                query=query_vector,
                limit=top_k,
                score_threshold=score_threshold,
                query_filter=query_filter,
            ).points,
        )

        return [
            {
                "id": str(hit.id),
                "score": hit.score,
                "payload": hit.payload or {},
            }
            for hit in results
        ]

    async def delete(self, ids: list[str]) -> None:
        """Delete points by ID."""
        import asyncio
        client = self._get_client()
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: client.delete(collection_name=self._collection, points_selector=[point_id(i) for i in ids]),
        )

    async def count(self) -> int:
        """Return total point count."""
        import asyncio
        client = self._get_client()
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: client.count(collection_name=self._collection),
        )
        return result.count
