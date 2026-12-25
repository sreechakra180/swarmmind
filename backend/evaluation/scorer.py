"""Multi-metric scoring engine with weighted aggregation."""

from __future__ import annotations

import structlog

from backend.core.models import EvaluationResult
from backend.evaluation.metrics import (
    compute_accuracy,
    compute_coherence,
    compute_completeness,
    compute_novelty,
    compute_source_use,
)

logger = structlog.get_logger(__name__)

# Default weights for the 5 metrics (must sum to 1.0)
DEFAULT_WEIGHTS: dict[str, float] = {
    "accuracy": 0.30,
    "coherence": 0.20,
    "completeness": 0.25,
    "novelty": 0.10,
    "source_use": 0.15,
}


class ResponseScorer:
    """Scores responses on 5 dimensions and computes a weighted aggregate."""

    def __init__(self, weights: dict[str, float] | None = None) -> None:
        self.weights = weights or DEFAULT_WEIGHTS
        # Validate weights sum to ~1.0
        total = sum(self.weights.values())
        if abs(total - 1.0) > 0.01:
            raise ValueError(f"Weights must sum to 1.0, got {total}")

    async def score(
        self,
        query: str,
        response: str,
        context: list[str] | None = None,
        reference: str | None = None,
    ) -> EvaluationResult:
        """Score a response on all 5 metrics."""
        # Compute individual scores
        accuracy = compute_accuracy(query, response, reference, context)
        coherence = compute_coherence(response)
        completeness = compute_completeness(query, response, context)
        novelty = compute_novelty(query, response, context)
        source_use = compute_source_use(response, context or [])

        # Weighted aggregation
        weighted_score = (
            self.weights["accuracy"] * accuracy
            + self.weights["coherence"] * coherence
            + self.weights["completeness"] * completeness
            + self.weights["novelty"] * novelty
            + self.weights["source_use"] * source_use
        )

        # Generate feedback
        feedback = self._generate_feedback(accuracy, coherence, completeness, novelty, source_use)

        logger.info(
            "response_scored",
            accuracy=f"{accuracy:.2f}",
            coherence=f"{coherence:.2f}",
            completeness=f"{completeness:.2f}",
            novelty=f"{novelty:.2f}",
            source_use=f"{source_use:.2f}",
            weighted=f"{weighted_score:.2f}",
        )

        return EvaluationResult(
            accuracy=accuracy,
            coherence=coherence,
            completeness=completeness,
            novelty=novelty,
            source_use=source_use,
            weighted_score=weighted_score,
            feedback=feedback,
        )

    @staticmethod
    def _generate_feedback(
        accuracy: float,
        coherence: float,
        completeness: float,
        novelty: float,
        source_use: float,
    ) -> str:
        """Generate human-readable feedback based on scores."""
        feedback_parts: list[str] = []

        # Identify strengths and weaknesses
        metrics = {
            "accuracy": accuracy,
            "coherence": coherence,
            "completeness": completeness,
            "novelty": novelty,
            "source use": source_use,
        }

        best = max(metrics, key=metrics.get)  # type: ignore[arg-type]
        worst = min(metrics, key=metrics.get)  # type: ignore[arg-type]

        if metrics[best] > 0.7:
            feedback_parts.append(f"Strong {best} ({metrics[best]:.2f})")
        if metrics[worst] < 0.4:
            feedback_parts.append(f"Needs improvement in {worst} ({metrics[worst]:.2f})")

        # Specific suggestions
        if accuracy < 0.5:
            feedback_parts.append("Consider verifying claims with more specific evidence.")
        if coherence < 0.5:
            feedback_parts.append("Improve logical flow with better transitions between ideas.")
        if completeness < 0.5:
            feedback_parts.append("Address more aspects of the query for a more complete answer.")
        if novelty < 0.3:
            feedback_parts.append("Try to offer more unique insights beyond restating the context.")
        if source_use < 0.4:
            feedback_parts.append("Better integrate and cite the provided source material.")

        return " | ".join(feedback_parts) if feedback_parts else "Response meets baseline quality."
