"""Fine-tuning worker with LoRA training and MLflow reporting."""

from __future__ import annotations

import asyncio
import signal
import time

import structlog

from backend.config import get_settings
from backend.storage.redis_client import RedisClient
from backend.storage.database import Database
from backend.training.trainer import LoRATrainer
from backend.training.dataset import TrainingDatasetBuilder
from backend.training.registry import ModelRegistry

logger = structlog.get_logger(__name__)


class TrainingWorker:
    """Background worker for LoRA fine-tuning jobs.

    Consumes training jobs from Redis queue, runs fine-tuning,
    and reports progress via MLflow and Redis pub/sub.
    """

    def __init__(self) -> None:
        self._redis = RedisClient()
        self._db = Database()
        self._trainer = LoRATrainer()
        self._dataset_builder = TrainingDatasetBuilder()
        self._registry = ModelRegistry()
        self._running = False
        self._queue_name = "training_jobs"

    async def start(self) -> None:
        """Start the training worker loop."""
        await self._redis.connect()
        await self._db.connect()
        self._running = True

        logger.info("training_worker_started", queue=self._queue_name)

        while self._running:
            try:
                job = await self._redis.dequeue(self._queue_name, timeout=5)
                if job is None:
                    continue

                await self._process_job(job)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("training_worker_error", error=str(e))
                await asyncio.sleep(1)

    async def stop(self) -> None:
        """Gracefully stop the worker."""
        self._running = False
        await self._redis.disconnect()
        await self._db.disconnect()
        logger.info("training_worker_stopped")

    async def _process_job(self, job: dict) -> None:
        """Process a single training job."""
        job_id = job.get("id", "unknown")
        data = job.get("data", {})

        logger.info("processing_training_job", job_id=job_id)

        try:
            # Report progress: building dataset
            await self._redis.set_training_progress(job_id, {
                "job_id": job_id,
                "status": "building_dataset",
                "progress": 0.1,
            })
            await self._redis.publish("training_events", {
                "type": "training_progress",
                "job_id": job_id,
                "stage": "building_dataset",
            })

            # Build training dataset
            min_score = data.get("min_score", 0.7)
            max_samples = data.get("max_samples", 1000)
            dataset_stats = await self._dataset_builder.build_dataset(
                min_score=min_score,
                max_samples=max_samples,
            )

            if dataset_stats["samples"] == 0:
                raise ValueError("No training samples found")

            # Report progress: training started
            await self._redis.set_training_progress(job_id, {
                "job_id": job_id,
                "status": "training",
                "progress": 0.3,
                "dataset_samples": dataset_stats["samples"],
            })
            await self._redis.publish("training_events", {
                "type": "training_progress",
                "job_id": job_id,
                "stage": "training",
                "samples": dataset_stats["samples"],
            })

            # Run training
            result = await self._trainer.train(
                dataset_path=dataset_stats["output"],
                epochs=data.get("epochs"),
                learning_rate=data.get("learning_rate"),
            )

            # Register model if training succeeded
            if result.get("status") == "completed" and result.get("model_path"):
                model_name = f"swarmmind-lora-{job_id}"
                self._registry.register(
                    model_name=model_name,
                    model_path=result["model_path"],
                    metrics={
                        "loss": result.get("loss"),
                        "trainable_params": result.get("trainable_params"),
                    },
                    base_model=get_settings().training_base_model,
                    training_config=data,
                )

                # Report to MLflow
                await self._report_mlflow(job_id, result)

            # Report completion
            await self._redis.set_training_progress(job_id, {
                "job_id": job_id,
                "status": result.get("status", "completed"),
                "progress": 1.0,
                "loss": result.get("loss"),
                "model_path": result.get("model_path"),
            })
            await self._redis.publish("training_events", {
                "type": "training_complete",
                "job_id": job_id,
                "result": result,
            })

            logger.info(
                "training_job_completed",
                job_id=job_id,
                status=result.get("status"),
                loss=result.get("loss"),
            )

        except Exception as e:
            logger.error("training_job_failed", job_id=job_id, error=str(e))
            await self._redis.set_training_progress(job_id, {
                "job_id": job_id,
                "status": "failed",
                "error": str(e),
            })
            await self._redis.publish("training_events", {
                "type": "training_failed",
                "job_id": job_id,
                "error": str(e),
            })

    async def _report_mlflow(self, job_id: str, result: dict) -> None:
        """Report training metrics to MLflow."""
        try:
            import mlflow
            settings = get_settings()
            mlflow.set_tracking_uri(settings.mlflow_tracking_uri)

            with mlflow.start_run(run_name=f"swarmmind-{job_id}"):
                # Log parameters
                mlflow.log_param("base_model", settings.training_base_model)
                mlflow.log_param("lora_rank", settings.training_lora_rank)
                mlflow.log_param("lora_alpha", settings.training_lora_alpha)
                mlflow.log_param("epochs", result.get("epochs"))
                mlflow.log_param("job_id", job_id)

                # Log metrics
                if result.get("loss") is not None:
                    mlflow.log_metric("training_loss", result["loss"])
                if result.get("trainable_params"):
                    mlflow.log_metric("trainable_params", result["trainable_params"])
                if result.get("elapsed_seconds"):
                    mlflow.log_metric("training_time_seconds", result["elapsed_seconds"])

                # Log artifacts
                if result.get("model_path"):
                    mlflow.log_artifact(result["model_path"])

            logger.info("mlflow_reported", job_id=job_id)
        except Exception as e:
            logger.warning("mlflow_report_failed", job_id=job_id, error=str(e))


async def main():
    """Entry point for the training worker."""
    worker = TrainingWorker()

    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(worker.stop()))

    await worker.start()


if __name__ == "__main__":
    asyncio.run(main())
