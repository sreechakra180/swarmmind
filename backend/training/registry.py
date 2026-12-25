"""Model versioning and promotion registry."""

from __future__ import annotations

import json
import os
import time
import structlog
from pathlib import Path

logger = structlog.get_logger(__name__)


class ModelRegistry:
    """Tracks model versions, metrics, and promotion status."""

    def __init__(self, registry_path: str = "/tmp/swarmmind_registry.json") -> None:
        self._path = registry_path
        self._registry: dict = self._load()

    def _load(self) -> dict:
        """Load registry from disk."""
        try:
            with open(self._path, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {"models": {}, "active": None, "history": []}

    def _save(self) -> None:
        """Persist registry to disk."""
        Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        with open(self._path, "w") as f:
            json.dump(self._registry, f, indent=2, default=str)

    def register(
        self,
        model_name: str,
        model_path: str,
        metrics: dict | None = None,
        base_model: str = "",
        training_config: dict | None = None,
    ) -> dict:
        """Register a new model version."""
        entry = {
            "name": model_name,
            "path": model_path,
            "registered_at": time.time(),
            "metrics": metrics or {},
            "base_model": base_model,
            "training_config": training_config or {},
            "status": "registered",
            "promoted": False,
        }

        self._registry["models"][model_name] = entry
        self._registry["history"].append({
            "action": "register",
            "model": model_name,
            "timestamp": time.time(),
        })

        self._save()
        logger.info("model_registered", name=model_name, path=model_path)
        return entry

    def promote(self, model_name: str) -> bool:
        """Promote a model to active production status."""
        if model_name not in self._registry["models"]:
            logger.warning("model_not_found", name=model_name)
            return False

        # Demote current active model
        current_active = self._registry.get("active")
        if current_active and current_active in self._registry["models"]:
            self._registry["models"][current_active]["promoted"] = False

        # Promote new model
        self._registry["models"][model_name]["promoted"] = True
        self._registry["models"][model_name]["status"] = "active"
        self._registry["active"] = model_name
        self._registry["history"].append({
            "action": "promote",
            "model": model_name,
            "previous": current_active,
            "timestamp": time.time(),
        })

        self._save()
        logger.info("model_promoted", name=model_name)
        return True

    def get_active(self) -> dict | None:
        """Get the currently active model."""
        active = self._registry.get("active")
        if active and active in self._registry["models"]:
            return self._registry["models"][active]
        return None

    def get_model(self, model_name: str) -> dict | None:
        """Get a specific model's registry entry."""
        return self._registry["models"].get(model_name)

    def list_models(self) -> list[dict]:
        """List all registered models."""
        return list(self._registry["models"].values())

    def get_history(self) -> list[dict]:
        """Get promotion/registration history."""
        return self._registry.get("history", [])

    def should_promote(self, model_name: str, threshold: float = 0.05) -> bool:
        """Check if a new model should be promoted over the current active."""
        new_model = self._registry["models"].get(model_name)
        if not new_model:
            return False

        active = self.get_active()
        if not active:
            return True  # No active model, promote

        new_score = new_model.get("metrics", {}).get("overall_score", 0.0)
        active_score = active.get("metrics", {}).get("overall_score", 0.0)

        return new_score > active_score + threshold
