"""Run a fine-tuning cycle: prepare the dataset, train, register, and promote if asked."""

import argparse
import asyncio
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.config import settings
from backend.training.dataset import TrainingDatasetBuilder
from backend.training.registry import ModelRegistry
from backend.training.trainer import LoRATrainer

DATASET_PATH = "/tmp/swarmmind_train.jsonl"
MIN_SAMPLES = 10


async def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a SwarmMind training cycle")
    parser.add_argument("--min-score", type=int, default=75, help="Minimum score for training samples (0 to 100)")
    parser.add_argument("--max-samples", type=int, default=1000, help="Max training samples")
    parser.add_argument("--epochs", type=int, default=3, help="Training epochs")
    parser.add_argument("--auto-promote", action="store_true", help="Make the new model active if the registry allows it")
    args = parser.parse_args(argv)

    print("📊 Step 1: Building training dataset...")
    dataset = await TrainingDatasetBuilder().build_dataset(
        min_score=args.min_score / 100,  # stored scores go from 0 to 1
        max_samples=args.max_samples,
        output_path=DATASET_PATH,
    )
    print(f"  Dataset: {dataset['samples']} samples")
    if dataset["samples"] < MIN_SAMPLES:
        print(f"  ⚠️  Not enough samples for training. Need at least {MIN_SAMPLES}.")
        return 1

    print("\n🏋️ Step 2: Running LoRA training...")
    result = await LoRATrainer().train(dataset_path=dataset["output"], epochs=args.epochs)
    if result["status"] != "completed":
        print(f"  ❌ Training failed: {result.get('error')}")
        return 1
    print(f"  ✅ Training complete. Loss: {result['loss']}")
    print(f"  📁 Model saved to: {result['model_path']}")

    print("\n📝 Step 3: Registering the model...")
    registry = ModelRegistry()
    name = f"lora-{int(time.time())}"
    registry.register(
        model_name=name,
        model_path=result["model_path"],
        metrics={"loss": result["loss"]},
        base_model=settings.training_base_model,
        training_config={"epochs": args.epochs, "samples": dataset["samples"]},
    )
    print(f"  ✅ Registered as: {name}")
    print("  Quality is not measured here: compare the models with ModelEvaluator before you use this one.")

    if args.auto_promote and registry.should_promote(name):
        registry.promote(name)
        print(f"\n🚀 Step 4: {name} is now the active model.")
    else:
        print("\n⏸️  Step 4: Not promoted.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
