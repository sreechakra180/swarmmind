"""Feedback loop handler — stores scored responses for self-improvement."""

from __future__ import annotations

import json
import time
import structlog

from backend.core.models import EvaluationResult

logger = structlog.get_logger(__name__)


class FeedbackLoop:
    """Collects scored responses and feeds them into the training pipeline.

    Stores high-quality responses as training examples and flags
    consistently low-scoring patterns for improvement.
    """

    def __init__(self, storage_path: str = "/tmp/swarmmind_feedback.jsonl") -> None:
        self._storage_path = storage_path
        self._buffer: list[dict] = []
        self._flush_size = 50

    async def record(
        self,
        query: str,
        response: str,
        evaluation: EvaluationResult,
        mode: str = "unknown",
        context: list[str] | None = None,
    ) -> None:
        """Record a scored response for potential training use."""
        entry = {
            "timestamp": time.time(),
            "query": query,
            "response": response,
            "scores": {
                "accuracy": evaluation.accuracy,
                "coherence": evaluation.coherence,
                "completeness": evaluation.completeness,
                "novelty": evaluation.novelty,
                "source_use": evaluation.source_use,
            },
            "weighted_score": evaluation.weighted_score,
            "feedback": evaluation.feedback,
            "mode": mode,
            "context": context[:3] if context else [],
        }

        self._buffer.append(entry)

        # Auto-flush when buffer is full
        if len(self._buffer) >= self._flush_size:
            await self.flush()

        logger.debug(
            "feedback_recorded",
            score=evaluation.weighted_score,
            mode=mode,
            buffer_size=len(self._buffer),
        )

    async def flush(self) -> int:
        """Write buffered entries to storage. Returns count written."""
        if not self._buffer:
            return 0

        entries = self._buffer[:]
        self._buffer.clear()

        try:
            with open(self._storage_path, "a", encoding="utf-8") as f:
                for entry in entries:
                    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            logger.info("feedback_flushed", count=len(entries), path=self._storage_path)
            return len(entries)
        except Exception as e:
            logger.error("feedback_flush_failed", error=str(e))
            # Put entries back in buffer
            self._buffer = entries + self._buffer
            return 0

    async def get_training_data(
        self,
        min_score: float = 0.7,
        max_samples: int = 1000,
    ) -> list[dict]:
        """Retrieve high-quality feedback entries for training."""
        entries: list[dict] = []

        try:
            with open(self._storage_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        entry = json.loads(line)
                        if entry.get("weighted_score", 0.0) >= min_score:
                            entries.append(entry)
                    except json.JSONDecodeError:
                        continue
        except FileNotFoundError:
            logger.warning("feedback_file_not_found", path=self._storage_path)

        # Sort by score descending and limit
        entries.sort(key=lambda e: e.get("weighted_score", 0.0), reverse=True)
        return entries[:max_samples]

    async def get_stats(self) -> dict:
        """Get feedback collection statistics."""
        total = 0
        high_quality = 0
        scores: list[float] = []

        try:
            with open(self._storage_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        entry = json.loads(line)
                        total += 1
                        score = entry.get("weighted_score", 0.0)
                        scores.append(score)
                        if score >= 0.7:
                            high_quality += 1
                    except json.JSONDecodeError:
                        continue
        except FileNotFoundError:
            pass

        avg_score = sum(scores) / len(scores) if scores else 0.0

        return {
            "total_entries": total,
            "high_quality_entries": high_quality,
            "average_score": round(avg_score, 3),
            "buffer_size": len(self._buffer),
        }
