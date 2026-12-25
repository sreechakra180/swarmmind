"""Tests for the training cycle. The training itself is replaced: it needs a GPU and a large model."""

import json

import pytest

from backend.training.dataset import TrainingDatasetBuilder
from backend.training.registry import ModelRegistry


def write_feedback(path, scores):
    rows = [{"query": f"q{i}", "response": f"answer {i}", "weighted_score": s} for i, s in enumerate(scores)]
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")


@pytest.mark.asyncio
async def test_dataset_keeps_only_good_answers(tmp_path):
    write_feedback(tmp_path / "f.jsonl", [0.9, 0.5, 0.8])
    stats = await TrainingDatasetBuilder(str(tmp_path / "f.jsonl")).build_dataset(0.7, output_path=str(tmp_path / "out.jsonl"))
    rows = [json.loads(line) for line in (tmp_path / "out.jsonl").read_text(encoding="utf-8").splitlines()]
    assert stats["samples"] == len(rows) == 2
    assert rows[0]["messages"][2]["content"] == "answer 0"


def test_only_a_clearly_better_model_is_promoted(tmp_path):
    registry = ModelRegistry(str(tmp_path / "r.json"))
    registry.register("a", "path/a", {"overall_score": 0.70})
    assert registry.should_promote("a") and registry.promote("a")
    registry.register("b", "path/b", {"overall_score": 0.72})
    registry.register("c", "path/c", {"overall_score": 0.80})
    assert not registry.should_promote("b")
    assert registry.should_promote("c") and registry.promote("c")
    assert ModelRegistry(str(tmp_path / "r.json")).get_active()["name"] == "c"


class FakeTrainer:
    result = {"status": "completed", "loss": 1.25, "model_path": "models/new"}

    async def train(self, dataset_path, epochs):
        return self.result


@pytest.fixture
def cycle(tmp_path, monkeypatch):
    from scripts import run_training_cycle as script
    feedback, registry = tmp_path / "f.jsonl", tmp_path / "r.json"
    monkeypatch.setattr(script, "TrainingDatasetBuilder", lambda: TrainingDatasetBuilder(str(feedback)))
    monkeypatch.setattr(script, "ModelRegistry", lambda: ModelRegistry(str(registry)))
    monkeypatch.setattr(script, "LoRATrainer", FakeTrainer)
    monkeypatch.setattr(script, "DATASET_PATH", str(tmp_path / "train.jsonl"))
    return script, feedback, registry


@pytest.mark.asyncio
async def test_cycle_registers_the_model(cycle):
    script, feedback, registry = cycle
    write_feedback(feedback, [0.9] * 12)
    assert await script.main(["--min-score", "75"]) == 0
    models = ModelRegistry(str(registry)).list_models()
    assert [m["path"] for m in models] == ["models/new"]
    assert ModelRegistry(str(registry)).get_active() is None  # promotion only with --auto-promote


@pytest.mark.asyncio
async def test_cycle_stops_without_enough_data(cycle):
    script, feedback, registry = cycle
    write_feedback(feedback, [0.9] * 3)
    assert await script.main([]) == 1
    assert not registry.exists()


@pytest.mark.asyncio
async def test_cycle_reports_failed_training(cycle, monkeypatch, capsys):
    script, feedback, registry = cycle
    write_feedback(feedback, [0.9] * 12)
    monkeypatch.setattr(FakeTrainer, "result", {"status": "failed", "error": "Missing dependency: trl"})
    assert await script.main([]) == 1
    assert "Missing dependency: trl" in capsys.readouterr().out
    assert not registry.exists()
