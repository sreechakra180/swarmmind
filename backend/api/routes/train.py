"""POST /train — Fine-tuning trigger; GET /train/status; POST /train/promote."""

from __future__ import annotations

import structlog
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.api.deps import (
    get_trainer,
    get_dataset_builder,
    get_model_registry,
    get_db,
    get_redis_client,
)
from backend.core.models import TrainingRequest, TrainingResult
from backend.training.trainer import LoRATrainer
from backend.training.dataset import TrainingDatasetBuilder
from backend.training.registry import ModelRegistry
from backend.storage.database import Database
from backend.storage.redis_client import RedisClient
from backend.storage.models import TrainingRun

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["train"])


class TrainTriggerResponse(BaseModel):
    job_id: str
    status: str
    message: str


class TrainStatusResponse(BaseModel):
    job_id: str
    status: str
    loss: float | None = None
    eval_score: float | None = None
    progress: dict | None = None


class PromoteRequest(BaseModel):
    version: str


@router.post("/train", response_model=TrainTriggerResponse)
async def trigger_training(
    request: TrainingRequest,
    trainer: LoRATrainer = Depends(get_trainer),
    dataset_builder: TrainingDatasetBuilder = Depends(get_dataset_builder),
    db: Database = Depends(get_db),
    redis: RedisClient = Depends(get_redis_client),
) -> TrainTriggerResponse:
    """Trigger a fine-tuning cycle.

    1. Builds a training dataset from high-scored query-response pairs
    2. Launches LoRA fine-tuning
    3. Returns a job ID for status tracking
    """
    try:
        # Build dataset
        dataset_stats = await dataset_builder.build_dataset(
            min_score=request.min_score,
            max_samples=request.max_samples,
        )

        if dataset_stats["samples"] == 0:
            raise HTTPException(
                status_code=400,
                detail="No training samples found. Need high-scored query-response pairs.",
            )

        # Start training
        result = await trainer.train(
            dataset_path=dataset_stats["output"],
            epochs=request.epochs,
            learning_rate=request.learning_rate,
        )

        job_id = result["job_id"]

        # Persist training run
        training_run = TrainingRun(
            job_id=job_id,
            status=result.get("status", "running"),
            dataset_path=dataset_stats["output"],
            epochs=request.epochs,
            learning_rate=request.learning_rate,
            config=result,
        )
        try:
            await db.save_training_run(training_run)
        except Exception as e:
            logger.warning("training_run_persistence_failed", error=str(e))

        # Cache progress in Redis
        await redis.set_training_progress(job_id, {
            "job_id": job_id,
            "status": result.get("status", "running"),
            "loss": result.get("loss"),
            "dataset_samples": dataset_stats["samples"],
        })

        return TrainTriggerResponse(
            job_id=job_id,
            status=result.get("status", "running"),
            message=f"Training started with {dataset_stats['samples']} samples.",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("training_trigger_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")


@router.get("/train/status", response_model=list[TrainStatusResponse])
async def get_training_status(
    db: Database = Depends(get_db),
    redis: RedisClient = Depends(get_redis_client),
) -> list[TrainStatusResponse]:
    """Get status of all training runs."""
    # Get from Redis cache (recent runs)
    # For full history, query database
    try:
        # Placeholder: in production, query TrainingRun table
        return []
    except Exception as e:
        logger.error("training_status_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/train/status/{job_id}", response_model=TrainStatusResponse)
async def get_training_job_status(
    job_id: str,
    db: Database = Depends(get_db),
    redis: RedisClient = Depends(get_redis_client),
) -> TrainStatusResponse:
    """Get status of a specific training job."""
    # Check Redis first
    cached = await redis.get_training_progress(job_id)
    if cached:
        return TrainStatusResponse(
            job_id=job_id,
            status=cached.get("status", "unknown"),
            loss=cached.get("loss"),
            progress=cached,
        )

    # Fall back to database
    run = await db.get_training_run(job_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Training job {job_id} not found")

    return TrainStatusResponse(
        job_id=run.job_id,
        status=run.status,
        loss=run.loss,
        eval_score=run.eval_score,
    )


@router.post("/train/promote/{version}")
async def promote_model(
    version: str,
    registry: ModelRegistry = Depends(get_model_registry),
    db: Database = Depends(get_db),
) -> dict:
    """Promote a model version to active production status."""
    try:
        success = registry.promote(version)
        if not success:
            raise HTTPException(status_code=404, detail=f"Model version '{version}' not found")

        # Also update in database
        await db.promote_model(version)

        return {
            "status": "promoted",
            "version": version,
            "message": f"Model '{version}' is now the active production model.",
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error("model_promotion_failed", version=version, error=str(e))
        raise HTTPException(status_code=500, detail=f"Promotion failed: {str(e)}")
