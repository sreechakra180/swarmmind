"""LLM-as-judge evaluation for higher-quality scoring."""

from __future__ import annotations

import json
import structlog

from backend.core.models import EvaluationResult
from backend.generation.base import LLMClient

logger = structlog.get_logger(__name__)

JUDGE_SYSTEM_PROMPT = """You are an expert evaluator. Score the given response on 5 metrics, each from 0.0 to 1.0:
1. accuracy: Factual correctness and reliability
2. coherence: Logical flow, readability, structure
3. completeness: How fully it addresses the query
4. novelty: Originality and depth of insight
5. source_use: Effective use of provided context

Return ONLY a JSON object with these keys: accuracy, coherence, completeness, novelty, source_use, feedback.
The feedback should be 1-2 sentences summarizing quality and improvement areas."""


class LLMJudge:
    """Uses an LLM to evaluate response quality with higher fidelity."""

    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm or LLMClient()

    async def evaluate(
        self,
        query: str,
        response: str,
        context: list[str] | None = None,
        reference: str | None = None,
    ) -> EvaluationResult:
        """Use LLM to score the response."""
        prompt_parts = [f"Query: {query}"]

        if context:
            ctx_text = "\n\n".join(context[:3])
            prompt_parts.append(f"Context:\n{ctx_text}")

        if reference:
            prompt_parts.append(f"Reference answer: {reference}")

        prompt_parts.append(f"Response to evaluate:\n{response}")
        prompt_parts.append(
            "\nReturn a JSON object with scores (0.0-1.0) for: "
            "accuracy, coherence, completeness, novelty, source_use. "
            "Also include a 'feedback' string."
        )

        user_prompt = "\n\n".join(prompt_parts)

        try:
            raw = await self.llm.complete(
                prompt=user_prompt,
                system=JUDGE_SYSTEM_PROMPT,
                temperature=0.1,  # low temp for consistent scoring
                max_tokens=500,
            )

            # Parse JSON response
            # Try to extract JSON from response (may be wrapped in markdown)
            json_str = raw
            if "```json" in raw:
                json_str = raw.split("```json")[1].split("```")[0]
            elif "```" in raw:
                json_str = raw.split("```")[1].split("```")[0]

            data = json.loads(json_str.strip())

            # Validate and clamp scores
            scores = {}
            for key in ("accuracy", "coherence", "completeness", "novelty", "source_use"):
                val = float(data.get(key, 0.5))
                scores[key] = max(0.0, min(1.0, val))

            # Compute weighted score
            weights = {"accuracy": 0.30, "coherence": 0.20, "completeness": 0.25, "novelty": 0.10, "source_use": 0.15}
            weighted = sum(weights[k] * scores[k] for k in weights)

            return EvaluationResult(
                **scores,
                weighted_score=weighted,
                feedback=data.get("feedback", "LLM evaluation complete."),
            )

        except (json.JSONDecodeError, KeyError, IndexError) as e:
            logger.warning("judge_parse_failed", error=str(e))
            # Fall back to heuristic scoring
            from backend.evaluation.scorer import ResponseScorer
            scorer = ResponseScorer()
            return await scorer.score(query, response, context, reference)
