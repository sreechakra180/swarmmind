"""Background worker consuming simulation jobs from Redis queue."""

from __future__ import annotations

import asyncio
import json
import signal
import sys
import time

import structlog

from backend.config import get_settings
from backend.storage.redis_client import RedisClient
from backend.storage.database import Database
from backend.storage.models import SimulationRun
from backend.swarm.engine import SwarmEngine
from backend.core.models import SimulationRequest, SimulationStatus

logger = structlog.get_logger(__name__)


class SimulationWorker:
    """Consumes simulation jobs from the Redis queue and executes them.

    Runs as a standalone process. Listens on queue:simulation_jobs,
    executes swarm simulations, and publishes progress events.
    """

    def __init__(self) -> None:
        self._redis = RedisClient()
        self._db = Database()
        self._engine = SwarmEngine()
        self._running = False
        self._queue_name = "simulation_jobs"

    async def start(self) -> None:
        """Start the worker loop."""
        await self._redis.connect()
        await self._db.connect()
        self._running = True

        logger.info("simulation_worker_started", queue=self._queue_name)

        while self._running:
            try:
                # Block-wait for a job (timeout=5s to allow graceful shutdown)
                job = await self._redis.dequeue(self._queue_name, timeout=5)
                if job is None:
                    continue

                await self._process_job(job)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("simulation_worker_error", error=str(e))
                await asyncio.sleep(1)

    async def stop(self) -> None:
        """Gracefully stop the worker."""
        self._running = False
        await self._redis.disconnect()
        await self._db.disconnect()
        logger.info("simulation_worker_stopped")

    async def _process_job(self, job: dict) -> None:
        """Process a single simulation job."""
        job_id = job.get("id", "unknown")
        data = job.get("data", {})

        logger.info("processing_simulation_job", job_id=job_id)

        try:
            # Build request from job data
            request = SimulationRequest(
                query=data["query"],
                num_agents=data.get("num_agents", 100),
                rounds=data.get("rounds", 5),
                consensus_threshold=data.get("consensus_threshold", 0.7),
                rag_context=data.get("rag_context", []),
            )

            # Run simulation
            result = await self._engine.simulate(request, stream=True)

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
            await self._db.save_simulation(sim_run)

            # Update Redis status
            await self._redis.set_simulation_status(result.id, {
                "id": result.id,
                "status": result.status.value,
                "completed_rounds": result.completed_rounds,
                "total_rounds": result.total_rounds,
                "final_consensus": result.final_consensus,
            })

            # Publish completion event
            await self._redis.publish("simulation_events", {
                "type": "simulation_complete",
                "simulation_id": result.id,
                "job_id": job_id,
                "final_consensus": result.final_consensus,
            })

            logger.info(
                "simulation_job_completed",
                job_id=job_id,
                simulation_id=result.id,
                consensus=result.final_consensus,
            )

        except Exception as e:
            logger.error("simulation_job_failed", job_id=job_id, error=str(e))
            await self._redis.publish("simulation_events", {
                "type": "simulation_failed",
                "job_id": job_id,
                "error": str(e),
            })


async def main():
    """Entry point for the simulation worker."""
    worker = SimulationWorker()

    # Handle graceful shutdown
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(worker.stop()))

    await worker.start()


if __name__ == "__main__":
    asyncio.run(main())
