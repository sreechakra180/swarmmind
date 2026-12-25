"""POST /simulate — Trigger swarm simulation; GET /simulate/{id} for status."""

from __future__ import annotations

import structlog
from fastapi import APIRouter, Depends, HTTPException

from backend.api.deps import get_swarm_engine, get_db, get_redis_client
from backend.core.models import SimulationRequest, SimulationResult, SimulationStatus
from backend.swarm.engine import SwarmEngine
from backend.storage.database import Database
from backend.storage.redis_client import RedisClient
from backend.storage.models import SimulationRun

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["simulate"])


@router.post("/simulate", response_model=dict)
async def trigger_simulation(
    request: SimulationRequest,
    engine: SwarmEngine = Depends(get_swarm_engine),
    db: Database = Depends(get_db),
    redis: RedisClient = Depends(get_redis_client),
) -> dict:
    """Trigger a swarm simulation asynchronously.

    Returns a simulation ID that can be polled via GET /simulate/{id}.
    The simulation runs in the background and publishes progress events.
    """
    try:
        # Run simulation (currently synchronous; for production, enqueue to worker)
        result = await engine.simulate(request, stream=True)

        # Persist to database
        sim_run = SimulationRun(
            id=result.id,
            query_text=request.query,
            status=result.status.value,
            num_agents=result.num_agents,
            total_rounds=result.total_rounds,
            completed_rounds=result.completed_rounds,
            final_consensus=result.final_consensus,
            consensus_answer=result.consensus_answer,
            visualization_data=result.visualization_data,
            rounds_data=[r.model_dump() for r in result.rounds],
        )
        try:
            await db.save_simulation(sim_run)
        except Exception as e:
            logger.warning("simulation_persistence_failed", error=str(e))

        # Cache status in Redis for fast lookups
        await redis.set_simulation_status(result.id, {
            "id": result.id,
            "status": result.status.value,
            "completed_rounds": result.completed_rounds,
            "total_rounds": result.total_rounds,
            "final_consensus": result.final_consensus,
        })

        return {
            "simulation_id": result.id,
            "status": result.status.value,
            "num_agents": result.num_agents,
            "total_rounds": result.total_rounds,
            "completed_rounds": result.completed_rounds,
            "final_consensus": result.final_consensus,
            "consensus_answer": result.consensus_answer,
            "visualization_data": result.visualization_data,
        }

    except Exception as e:
        logger.error("simulation_trigger_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")


@router.get("/simulate/{sim_id}")
async def get_simulation(
    sim_id: str,
    db: Database = Depends(get_db),
    redis: RedisClient = Depends(get_redis_client),
) -> dict:
    """Get simulation status and results by ID.

    Checks Redis cache first for fast lookups, falls back to database.
    """
    # Try Redis first
    cached = await redis.get_simulation_status(sim_id)
    if cached:
        return cached

    # Fall back to database
    sim = await db.get_simulation(sim_id)
    if not sim:
        raise HTTPException(status_code=404, detail=f"Simulation {sim_id} not found")

    return {
        "id": sim.id,
        "query": sim.query_text,
        "status": sim.status,
        "num_agents": sim.num_agents,
        "total_rounds": sim.total_rounds,
        "completed_rounds": sim.completed_rounds,
        "final_consensus": sim.final_consensus,
        "consensus_answer": sim.consensus_answer,
        "visualization_data": sim.visualization_data,
        "created_at": sim.created_at.isoformat() if sim.created_at else None,
        "completed_at": sim.completed_at.isoformat() if sim.completed_at else None,
    }
