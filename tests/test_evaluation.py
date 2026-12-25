"""Tests for the evaluation system. All scores go from 0 to 1."""

import json

import pytest

from backend.evaluation.judge import LLMJudge
from backend.evaluation.metrics import (
    compute_accuracy,
    compute_coherence,
    compute_completeness,
    compute_novelty,
    compute_source_use,
)
from backend.evaluation.scorer import DEFAULT_WEIGHTS, ResponseScorer

GOOD = (
    "Machine learning is a branch of artificial intelligence. It learns patterns from data. "
    "For example, a model can learn to find spam. Therefore, it does not need fixed rules."
)


def test_accuracy_prefers_the_answer_that_matches_the_reference():
    reference = "Paris is the capital of France."
    right = compute_accuracy("q", "The capital of France is Paris.", reference)
    wrong = compute_accuracy("q", "Bananas grow in warm countries.", reference)
    assert 0 <= wrong < right <= 1


def test_coherence_of_clear_text():
    assert compute_coherence(GOOD) > 0.5
    assert compute_coherence(GOOD) > compute_coherence("bad")


def test_completeness_prefers_the_answer_to_the_question():
    query = "What is machine learning?"
    assert compute_completeness(query, GOOD) > compute_completeness(query, "No idea.")


def test_novelty_and_source_use_stay_in_range():
    context = ["Machine learning learns from data.", "Spam filters use machine learning models."]
    assert 0 <= compute_novelty("q", GOOD, context) <= 1
    assert 0 <= compute_source_use(GOOD, context) <= 1
    assert compute_source_use(GOOD, context) > compute_source_use("Bananas are yellow.", context)


@pytest.mark.asyncio
async def test_scorer_gives_the_weighted_sum():
    result = await ResponseScorer().score("What is machine learning?", GOOD, context=["Machine learning learns from data."])
    expected = sum(weight * getattr(result, name) for name, weight in DEFAULT_WEIGHTS.items())
    assert result.weighted_score == pytest.approx(expected)
    assert result.feedback


@pytest.mark.asyncio
async def test_better_answer_scores_higher():
    scorer = ResponseScorer()
    good = await scorer.score("What is machine learning?", GOOD)
    bad = await scorer.score("What is machine learning?", "bad")
    assert good.weighted_score > bad.weighted_score


def test_weights_must_add_up_to_one():
    assert sum(DEFAULT_WEIGHTS.values()) == pytest.approx(1.0)
    with pytest.raises(ValueError):
        ResponseScorer({**DEFAULT_WEIGHTS, "accuracy": 0.9})


class FakeModel:
    def __init__(self, answer):
        self.answer = answer

    async def complete(self, **kwargs):
        return self.answer


@pytest.mark.asyncio
async def test_judge_reads_json_and_limits_scores():
    scores = {"accuracy": 7, "coherence": 0.5, "completeness": 0.5, "novelty": -1, "source_use": 0.5, "feedback": "ok"}
    result = await LLMJudge(FakeModel("```json\n" + json.dumps(scores) + "\n```")).evaluate("q", GOOD)
    assert (result.accuracy, result.novelty, result.feedback) == (1.0, 0.0, "ok")


@pytest.mark.asyncio
async def test_judge_falls_back_when_the_model_sends_no_json():
    result = await LLMJudge(FakeModel("I like this answer.")).evaluate("What is machine learning?", GOOD)
    assert result == await ResponseScorer().score("What is machine learning?", GOOD)
