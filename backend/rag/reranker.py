"""Cross-encoder reranking for retrieval results."""

from __future__ import annotations

import structlog

from backend.core.models import DocumentChunk

logger = structlog.get_logger(__name__)


class CrossEncoderReranker:
    """Reranks retrieval results using a cross-encoder model.

    Falls back to a simpler heuristic-based reranker if the cross-encoder
    model is not available.
    """

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2") -> None:
        self._model_name = model_name
        self._model: object | None = None

    def _load_model(self) -> object | None:
        if self._model is None:
            try:
                from sentence_transformers import CrossEncoder
                self._model = CrossEncoder(self._model_name)
                logger.info("loaded_reranker", model=self._model_name)
            except Exception as e:
                logger.warning("reranker_load_failed", error=str(e))
                self._model = "fallback"
        return self._model if self._model != "fallback" else None

    async def rerank(
        self,
        query: str,
        chunks: list[DocumentChunk],
        scores: list[float],
        top_k: int = 5,
    ) -> tuple[list[DocumentChunk], list[float]]:
        """Rerank chunks by relevance to query.

        Returns (reranked_chunks, reranked_scores).
        """
        if not chunks:
            return [], []

        model = self._load_model()

        if model is not None:
            # Cross-encoder reranking
            import asyncio
            pairs = [(query, chunk.content) for chunk in chunks]
            loop = asyncio.get_event_loop()
            new_scores = await loop.run_in_executor(None, self._predict_sync, model, pairs)
            paired = sorted(zip(new_scores, chunks), key=lambda x: x[0], reverse=True)
        else:
            # Fallback: heuristic reranking based on term overlap
            new_scores = self._heuristic_scores(query, chunks)
            paired = sorted(zip(new_scores, chunks), key=lambda x: x[0], reverse=True)

        reranked_scores, reranked_chunks = zip(*paired)
        return list(reranked_chunks)[:top_k], [float(s) for s in reranked_scores][:top_k]

    @staticmethod
    def _predict_sync(model: object, pairs: list[tuple[str, str]]) -> list[float]:
        """Run cross-encoder predictions synchronously."""
        scores = model.predict(pairs)  # type: ignore[union-attr]
        # Normalize to 0-1
        min_s, max_s = min(scores), max(scores)
        if max_s - min_s < 1e-6:
            return [0.5] * len(scores)
        return [(s - min_s) / (max_s - min_s) for s in scores]

    @staticmethod
    def _heuristic_scores(query: str, chunks: list[DocumentChunk]) -> list[float]:
        """Simple term-overlap scoring as fallback."""
        query_terms = set(query.lower().split())
        scores: list[float] = []
        for chunk in chunks:
            chunk_terms = set(chunk.content.lower().split())
            overlap = len(query_terms & chunk_terms)
            total = len(query_terms) or 1
            # Also reward shorter chunks (more focused)
            length_penalty = min(1.0, 200.0 / max(len(chunk.content), 1))
            score = (overlap / total) * 0.7 + length_penalty * 0.3
            scores.append(score)
        return scores
