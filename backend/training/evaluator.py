"""A/B testing and model comparison for trained models."""

from __future__ import annotations

import structlog

from backend.core.models import EvaluationResult
from backend.evaluation.scorer import ResponseScorer

logger = structlog.get_logger(__name__)


class ModelEvaluator:
    """Evaluates and compares trained models using A/B testing."""

    def __init__(self) -> None:
        self._scorer = ResponseScorer()

    async def evaluate_model(
        self,
        model_name: str,
        test_queries: list[dict],
        generator: object,
    ) -> dict:
        """Evaluate a model against a set of test queries.

        Args:
            model_name: Name/identifier of the model
            test_queries: List of {"query": str, "context": list[str], "reference": str}
            generator: Generator instance to use for inference

        Returns:
            Evaluation metrics summary
        """
        scores_list: list[dict[str, float]] = []

        for tq in test_queries:
            query = tq["query"]
            context = tq.get("context", [])
            reference = tq.get("reference")

            # Generate response
            response = await generator.generate(query, context=context)

            # Score it
            eval_result = await self._scorer.score(
                query=query,
                response=response,
                context=context,
                reference=reference,
            )

            scores_list.append({
                "accuracy": eval_result.accuracy,
                "coherence": eval_result.coherence,
                "completeness": eval_result.completeness,
                "novelty": eval_result.novelty,
                "source_use": eval_result.source_use,
                "weighted": eval_result.weighted_score,
            })

        # Aggregate scores
        if not scores_list:
            return {"model": model_name, "error": "No test queries evaluated"}

        metrics = {}
        for key in scores_list[0]:
            values = [s[key] for s in scores_list]
            metrics[key] = {
                "mean": sum(values) / len(values),
                "min": min(values),
                "max": max(values),
            }

        return {
            "model": model_name,
            "num_queries": len(scores_list),
            "metrics": metrics,
            "overall_score": metrics["weighted"]["mean"],
        }

    async def compare_models(
        self,
        model_a_name: str,
        model_b_name: str,
        test_queries: list[dict],
        generator_a: object,
        generator_b: object,
    ) -> dict:
        """Run A/B comparison between two models."""
        results_a = await self.evaluate_model(model_a_name, test_queries, generator_a)
        results_b = await self.evaluate_model(model_b_name, test_queries, generator_b)

        score_a = results_a.get("overall_score", 0.0)
        score_b = results_b.get("overall_score", 0.0)

        winner = model_a_name if score_a > score_b else model_b_name
        margin = abs(score_a - score_b)

        return {
            "model_a": results_a,
            "model_b": results_b,
            "winner": winner,
            "margin": round(margin, 4),
            "significant": margin > 0.05,
        }
