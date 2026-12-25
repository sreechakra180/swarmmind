"""POST /evaluate — Multi-metric scoring endpoint."""

from __future__ import annotations

import structlog
from fastapi import APIRouter, Depends, HTTPException

from backend.api.deps import get_scorer
from backend.core.models import EvaluationRequest, EvaluationResult
from backend.evaluation.scorer import ResponseScorer

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["evaluate"])


@router.post("/evaluate", response_model=EvaluationResult)
async def evaluate_response(
    request: EvaluationRequest,
    scorer: ResponseScorer = Depends(get_scorer),
) -> EvaluationResult:
    """Score a response on 5 dimensions: accuracy, coherence, completeness, novelty, source_use.

    Optionally accepts a reference answer for accuracy comparison.
    """
    try:
        result = await scorer.score(
            query=request.query,
            response=request.response,
            context=request.context,
            reference=request.reference,
        )
        return result

    except Exception as e:
        logger.error("evaluation_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {str(e)}")
