"""Weekly training cycle scheduler."""

from __future__ import annotations

import asyncio
import time
import structlog

logger = structlog.get_logger(__name__)


class TrainingScheduler:
    """Manages periodic training cycles.

    Runs on a configurable interval (default: weekly) to:
    1. Collect high-quality feedback data
    2. Build training dataset
    3. Run LoRA fine-tuning
    4. Evaluate the new model
    5. Promote if better than current active
    """

    def __init__(
        self,
        interval_seconds: int = 7 * 24 * 3600,  # weekly
        min_score: float = 0.7,
        max_samples: int = 1000,
        promotion_threshold: float = 0.05,
    ) -> None:
        self._interval = interval_seconds
        self._min_score = min_score
        self._max_samples = max_samples
        self._promotion_threshold = promotion_threshold
        self._running = False
        self._task: asyncio.Task | None = None
        self._last_run: float = 0.0
        self._run_count: int = 0

    async def start(self) -> None:
        """Start the scheduler loop."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop())
        logger.info("training_scheduler_started", interval=self._interval)

    async def stop(self) -> None:
        """Stop the scheduler."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("training_scheduler_stopped")

    async def run_now(self) -> dict:
        """Trigger an immediate training cycle."""
        return await self._execute_cycle()

    async def _loop(self) -> None:
        """Main scheduler loop."""
        while self._running:
            now = time.time()
            elapsed = now - self._last_run
            if elapsed >= self._interval:
                try:
                    result = await self._execute_cycle()
                    logger.info("scheduled_cycle_complete", **result)
                except Exception as e:
                    logger.error("scheduled_cycle_failed", error=str(e))
                self._last_run = time.time()
                self._run_count += 1

            await asyncio.sleep(60)  # check every minute

    async def _execute_cycle(self) -> dict:
        """Execute one training cycle."""
        from backend.training.dataset import TrainingDatasetBuilder
        from backend.training.trainer import LoRATrainer
        from backend.training.registry import ModelRegistry

        start = time.monotonic()
        logger.info("training_cycle_start", run=self._run_count)

        # 1. Build dataset
        builder = TrainingDatasetBuilder()
        dataset_stats = await builder.build_dataset(
            min_score=self._min_score,
            max_samples=self._max_samples,
        )

        if dataset_stats["samples"] == 0:
            return {"status": "skipped", "reason": "no_training_data"}

        # 2. Train
        trainer = LoRATrainer()
        train_result = await trainer.train(
            dataset_path=dataset_stats["output"],
            epochs=3,
        )

        if train_result.get("status") == "failed":
            return {"status": "failed", "error": train_result.get("error")}

        # 3. Register model
        registry = ModelRegistry()
        model_name = f"lora-{self._run_count}-{int(time.time())}"
        registry.register(
            model_name=model_name,
            model_path=train_result.get("model_path", ""),
            metrics={"loss": train_result.get("loss")},
            base_model="swarmmind-base",
            training_config=train_result,
        )

        # 4. Check promotion
        promoted = False
        if registry.should_promote(model_name, self._promotion_threshold):
            promoted = registry.promote(model_name)

        elapsed = time.monotonic() - start
        return {
            "status": "completed",
            "model_name": model_name,
            "dataset_samples": dataset_stats["samples"],
            "loss": train_result.get("loss"),
            "promoted": promoted,
            "elapsed": round(elapsed, 1),
        }

    @property
    def status(self) -> dict:
        return {
            "running": self._running,
            "interval_seconds": self._interval,
            "last_run": self._last_run,
            "run_count": self._run_count,
            "next_run_in": max(0, self._interval - (time.time() - self._last_run)) if self._last_run else self._interval,
        }
