"""Dataset preparation from scored responses for fine-tuning."""

from __future__ import annotations

import json
import structlog
from pathlib import Path

logger = structlog.get_logger(__name__)


class TrainingDatasetBuilder:
    """Builds training datasets from high-quality scored feedback entries."""

    def __init__(self, feedback_path: str = "/tmp/swarmmind_feedback.jsonl") -> None:
        self._feedback_path = feedback_path

    async def build_dataset(
        self,
        min_score: float = 0.7,
        max_samples: int = 1000,
        output_path: str = "/tmp/swarmmind_train.jsonl",
        format: str = "chatml",
    ) -> dict:
        """Build a training dataset from feedback entries.

        Args:
            min_score: Minimum weighted score to include
            max_samples: Maximum number of samples
            output_path: Where to write the dataset
            format: Dataset format - "chatml", "alpaca", or "completion"

        Returns:
            Stats about the built dataset
        """
        entries = await self._load_entries(min_score, max_samples)

        if not entries:
            logger.warning("no_training_data", min_score=min_score)
            return {"samples": 0, "output": output_path}

        formatted = []
        for entry in entries:
            if format == "chatml":
                formatted.append(self._format_chatml(entry))
            elif format == "alpaca":
                formatted.append(self._format_alpaca(entry))
            else:
                formatted.append(self._format_completion(entry))

        # Write dataset
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            for item in formatted:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")

        stats = {
            "samples": len(formatted),
            "output": output_path,
            "format": format,
            "avg_score": sum(e.get("weighted_score", 0) for e in entries) / len(entries),
            "min_score": min(e.get("weighted_score", 0) for e in entries),
            "max_score": max(e.get("weighted_score", 0) for e in entries),
        }

        logger.info("dataset_built", **stats)
        return stats

    async def _load_entries(self, min_score: float, max_samples: int) -> list[dict]:
        """Load high-quality entries from feedback storage."""
        entries: list[dict] = []
        try:
            with open(self._feedback_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        entry = json.loads(line)
                        if entry.get("weighted_score", 0.0) >= min_score:
                            entries.append(entry)
                    except json.JSONDecodeError:
                        continue
        except FileNotFoundError:
            logger.warning("feedback_file_not_found", path=self._feedback_path)

        entries.sort(key=lambda e: e.get("weighted_score", 0.0), reverse=True)
        return entries[:max_samples]

    @staticmethod
    def _format_chatml(entry: dict) -> dict:
        """Format as ChatML messages."""
        messages = [
            {"role": "system", "content": "You are a helpful, accurate assistant."},
            {"role": "user", "content": entry["query"]},
            {"role": "assistant", "content": entry["response"]},
        ]
        return {
            "messages": messages,
            "metadata": {
                "score": entry.get("weighted_score", 0.0),
                "mode": entry.get("mode", "unknown"),
            },
        }

    @staticmethod
    def _format_alpaca(entry: dict) -> dict:
        """Format as Alpaca instruction dataset."""
        context = ""
        if entry.get("context"):
            context = "\n\n".join(entry["context"][:2])

        return {
            "instruction": entry["query"],
            "input": context,
            "output": entry["response"],
            "metadata": {"score": entry.get("weighted_score", 0.0)},
        }

    @staticmethod
    def _format_completion(entry: dict) -> dict:
        """Format as plain text completion."""
        prompt = f"Question: {entry['query']}\n\nAnswer:"
        completion = entry["response"]
        return {
            "prompt": prompt,
            "completion": completion,
            "metadata": {"score": entry.get("weighted_score", 0.0)},
        }
