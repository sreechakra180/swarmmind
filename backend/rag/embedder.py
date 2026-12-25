"""Embedding service using sentence-transformers."""

from __future__ import annotations

import structlog
import numpy as np
from numpy.typing import NDArray

logger = structlog.get_logger(__name__)


class EmbeddingService:
    """Wraps sentence-transformers for text embedding."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        self._model_name = model_name
        self._model: object | None = None

    def _load_model(self) -> object:
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            logger.info("loading_embedding_model", model=self._model_name)
            self._model = SentenceTransformer(self._model_name)
        return self._model

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts and return list of embedding vectors."""
        import asyncio
        model = self._load_model()
        loop = asyncio.get_event_loop()
        embeddings = await loop.run_in_executor(None, self._encode_sync, model, texts)
        return [emb.tolist() for emb in embeddings]

    async def embed_query(self, query: str) -> list[float]:
        """Embed a single query string."""
        results = await self.embed_texts([query])
        return results[0]

    @staticmethod
    def _encode_sync(model: object, texts: list[str]) -> NDArray[np.float32]:
        """Synchronous encode (runs in thread pool)."""
        return model.encode(texts, normalize_embeddings=True, show_progress_bar=False)  # type: ignore[union-attr]

    @property
    def dimension(self) -> int:
        return 384  # all-MiniLM-L6-v2 default
