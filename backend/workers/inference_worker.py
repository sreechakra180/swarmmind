"""LLM inference worker with batching and model caching."""

from __future__ import annotations

import asyncio
import signal
import time
from collections import defaultdict

import structlog

from backend.config import get_settings
from backend.storage.redis_client import RedisClient
from backend.generation.base import LLMClient

logger = structlog.get_logger(__name__)


class InferenceWorker:
    """Processes LLM inference requests from Redis queue.

    Supports:
    - Batch processing for throughput
    - Model caching (no reload per request)
    - Priority queuing
    - Progress reporting via Redis pub/sub
    """

    def __init__(self, batch_size: int = 8, batch_timeout: float = 0.5) -> None:
        self._redis = RedisClient()
        self._llm = LLMClient()
        self._running = False
        self._queue_name = "inference_jobs"
        self._batch_size = batch_size
        self._batch_timeout = batch_timeout
        self._request_count = 0
        self._error_count = 0

    async def start(self) -> None:
        """Start the inference worker loop."""
        await self._redis.connect()
        self._running = True

        logger.info(
            "inference_worker_started",
            queue=self._queue_name,
            batch_size=self._batch_size,
        )

        while self._running:
            try:
                # Collect a batch of requests
                batch: list[dict] = []
                deadline = time.monotonic() + self._batch_timeout

                while len(batch) < self._batch_size and time.monotonic() < deadline:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        break
                    job = await self._redis.dequeue(
                        self._queue_name,
                        timeout=min(remaining, 1.0),
                    )
                    if job:
                        batch.append(job)

                if batch:
                    await self._process_batch(batch)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("inference_worker_error", error=str(e))
                await asyncio.sleep(1)

    async def stop(self) -> None:
        """Gracefully stop the worker."""
        self._running = False
        await self._llm.close()
        await self._redis.disconnect()
        logger.info(
            "inference_worker_stopped",
            total_requests=self._request_count,
            errors=self._error_count,
        )

    async def _process_batch(self, batch: list[dict]) -> None:
        """Process a batch of inference requests concurrently."""
        tasks = []
        for job in batch:
            tasks.append(self._process_single(job))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        for job, result in zip(batch, results):
            job_id = job.get("id", "unknown")
            if isinstance(result, Exception):
                logger.error("inference_job_failed", job_id=job_id, error=str(result))
                self._error_count += 1
                await self._redis.publish("inference_events", {
                    "type": "inference_failed",
                    "job_id": job_id,
                    "error": str(result),
                })
            else:
                # Cache the result
                await self._redis.cache_set(
                    f"inference_result:{job_id}",
                    result,
                    ttl=3600,
                )
                await self._redis.publish("inference_events", {
                    "type": "inference_complete",
                    "job_id": job_id,
                })

    async def _process_single(self, job: dict) -> dict:
        """Process a single inference request."""
        data = job.get("data", {})
        self._request_count += 1

        prompt = data.get("prompt", "")
        system = data.get("system", "")
        model = data.get("model")
        temperature = data.get("temperature")
        max_tokens = data.get("max_tokens")

        start = time.monotonic()
        response = await self._llm.complete(
            prompt=prompt,
            system=system,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        elapsed = time.monotonic() - start

        return {
            "job_id": job.get("id"),
            "response": response,
            "model": model or get_settings().llm_model,
            "elapsed_seconds": round(elapsed, 3),
            "token_count": len(response.split()),  # rough estimate
        }


async def main():
    """Entry point for the inference worker."""
    worker = InferenceWorker()

    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(worker.stop()))

    await worker.start()


if __name__ == "__main__":
    asyncio.run(main())
