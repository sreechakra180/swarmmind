"""POST /query — Main query processing endpoint."""

from __future__ import annotations

import structlog
from fastapi import APIRouter, Depends, HTTPException

from backend.api.deps import get_orchestrator, get_db
from backend.core.models import QueryRequest, QueryResponse, GenerationMode
from backend.core.orchestrator import Orchestrator
from backend.storage.database import Database

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["query"])


@router.post("/query", response_model=QueryResponse)
async def process_query(
    request: QueryRequest,
    orchestrator: Orchestrator = Depends(get_orchestrator),
    db: Database = Depends(get_db),
) -> QueryResponse:
    """Process a query through the full SwarmMind pipeline.

    Accepts a query string with optional parameters:
    - mode: Force a specific generation mode (rag/swarm/hybrid/direct)
    - num_agents: Number of swarm agents (10-500)
    - rounds: Number of simulation rounds (1-20)
    - context: Additional context documents
    - metadata: Arbitrary metadata

    Returns the response with scores, sources, and classification metadata.
    """
    try:
        # Process through orchestrator
        response = await orchestrator.process_query(request)

        # Persist to database (fire-and-forget for performance)
        try:
            query_record = await db.save_query(
                text=request.query,
                classification_type=response.classification.query_type.value,
                classification_confidence=response.classification.confidence,
                recommended_mode=response.classification.recommended_mode.value,
                metadata=request.metadata,
            )
            response_record = await db.save_response(
                query_id=query_record.id,
                answer=response.answer,
                mode_used=response.mode_used.value,
                sources=response.sources,
                simulation_id=response.simulation_id,
            )
            await db.save_score(
                response_id=response_record.id,
                accuracy=response.scores.get("accuracy", 0.0),
                coherence=response.scores.get("coherence", 0.0),
                completeness=response.scores.get("completeness", 0.0),
                novelty=response.scores.get("novelty", 0.0),
                source_use=response.scores.get("source_use", 0.0),
                weighted_score=response.weighted_score,
            )
        except Exception as e:
            logger.warning("query_persistence_failed", error=str(e))

        return response

    except Exception as e:
        logger.error("query_processing_failed", error=str(e), query=request.query[:200])
        raise HTTPException(status_code=500, detail=f"Query processing failed: {str(e)}")
