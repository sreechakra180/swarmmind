"""Redis client for queuing, caching, and pub/sub."""

from __future__ import annotations

import json
import time
from typing import Any

import structlog

from backend.config import get_settings

logger = structlog.get_logger(__name__)


class RedisClient:
    """Async Redis client wrapping redis-py with connection pooling."""

    def __init__(self) -> None:
        settings = get_settings()
        self._url = settings.redis_url
        self._client = None

    async def connect(self) -> None:
        """Create the Redis connection pool."""
        import redis.asyncio as aioredis
        self._client = aioredis.from_url(
            self._url,
            decode_responses=True,
            max_connections=20,
        )
        # Verify connectivity
        await self._client.ping()
        logger.info("redis_connected", url=self._url.split("@")[-1])

    async def disconnect(self) -> None:
        """Close the Redis connection pool."""
        if self._client:
            await self._client.aclose()
            self._client = None
            logger.info("redis_disconnected")

    def _ensure_connected(self):
        if not self._client:
            raise RuntimeError("Redis not connected. Call connect() first.")
        return self._client

    # ── Queue operations ──────────────────────────────────────────────────

    async def enqueue(self, queue: str, data: dict, priority: int = 0) -> str:
        """Push a job onto a Redis list queue. Returns job ID."""
        import uuid
        client = self._ensure_connected()
        job_id = str(uuid.uuid4())
        job = {
            "id": job_id,
            "data": data,
            "priority": priority,
            "enqueued_at": time.time(),
        }
        await client.lpush(f"queue:{queue}", json.dumps(job))
        logger.info("job_enqueued", queue=queue, job_id=job_id)
        return job_id

    async def dequeue(self, queue: str, timeout: int = 0) -> dict | None:
        """Pop a job from the queue. Blocks up to `timeout` seconds if 0, returns immediately."""
        client = self._ensure_connected()
        key = f"queue:{queue}"

        if timeout > 0:
            result = await client.brpop(key, timeout=timeout)
            if result:
                return json.loads(result[1])
            return None
        else:
            result = await client.rpop(key)
            if result:
                return json.loads(result)
            return None

    async def queue_length(self, queue: str) -> int:
        """Get the number of items in a queue."""
        client = self._ensure_connected()
        return await client.llen(f"queue:{queue}")

    # ── Caching ───────────────────────────────────────────────────────────

    async def cache_set(self, key: str, value: Any, ttl: int = 3600) -> None:
        """Set a cache value with TTL in seconds."""
        client = self._ensure_connected()
        serialized = json.dumps(value, default=str)
        await client.setex(f"cache:{key}", ttl, serialized)

    async def cache_get(self, key: str) -> Any | None:
        """Get a cached value, returns None if missing/expired."""
        client = self._ensure_connected()
        raw = await client.get(f"cache:{key}")
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw

    async def cache_delete(self, key: str) -> bool:
        """Delete a cache key."""
        client = self._ensure_connected()
        return bool(await client.delete(f"cache:{key}"))

    async def cache_exists(self, key: str) -> bool:
        """Check if a cache key exists."""
        client = self._ensure_connected()
        return bool(await client.exists(f"cache:{key}"))

    # ── Pub/Sub ───────────────────────────────────────────────────────────

    async def publish(self, channel: str, message: dict) -> int:
        """Publish a message to a Redis channel. Returns number of subscribers."""
        client = self._ensure_connected()
        return await client.publish(channel, json.dumps(message, default=str))

    def subscribe(self, *channels: str):
        """Create a pub/sub subscription. Returns the pubsub object."""
        client = self._ensure_connected()
        pubsub = client.pubsub()
        return pubsub

    # ── Simulation state ──────────────────────────────────────────────────

    async def set_simulation_status(self, sim_id: str, status: dict) -> None:
        """Store simulation status for quick lookup."""
        await self.cache_set(f"sim:{sim_id}", status, ttl=7200)

    async def get_simulation_status(self, sim_id: str) -> dict | None:
        """Retrieve simulation status."""
        return await self.cache_get(f"sim:{sim_id}")

    # ── Training progress ─────────────────────────────────────────────────

    async def set_training_progress(self, job_id: str, progress: dict) -> None:
        """Store training progress."""
        await self.cache_set(f"train:{job_id}", progress, ttl=86400)

    async def get_training_progress(self, job_id: str) -> dict | None:
        """Retrieve training progress."""
        return await self.cache_get(f"train:{job_id}")

    # ── Health ─────────────────────────────────────────────────────────────

    async def health_check(self) -> bool:
        """Check if Redis is reachable."""
        try:
            client = self._ensure_connected()
            return await client.ping()
        except Exception:
            return False


# Module-level singleton
_redis: RedisClient | None = None


def get_redis() -> RedisClient:
    """Get the global Redis instance."""
    global _redis
    if _redis is None:
        _redis = RedisClient()
    return _redis
