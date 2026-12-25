"""Tests for the query classifier."""

import pytest

from backend.core.classifier import classify_query
from backend.core.models import GenerationMode, QueryRequest, QueryType
from backend.core.router import route_query


@pytest.mark.parametrize("query, expected", [
    ("What is the capital of France?", QueryType.FACTUAL),
    ("Compare the pros and cons of React vs Vue for enterprise apps", QueryType.ANALYTICAL),
    ("Write a short story about a robot learning to love", QueryType.CREATIVE),
    ("How do I install Python on Windows?", QueryType.PROCEDURAL),
    ("Should I learn Rust or Go?", QueryType.OPINION),
])
def test_query_type(query, expected):
    result = classify_query(query)
    assert result.query_type == expected
    assert result.confidence > 0.5


@pytest.mark.parametrize("query", ["", "zzz qqq"])
def test_unclear_query_has_low_confidence(query):
    result = classify_query(query)
    assert result.query_type == QueryType.AMBIGUOUS
    assert result.confidence < 0.5


def test_factual_query_is_routed_to_search():
    query = "What is the capital of France?"
    route = route_query(QueryRequest(query=query), classify_query(query))
    assert route.mode == GenerationMode.RAG
    assert route.use_rag and not route.use_swarm


def test_user_choice_wins_over_the_classifier():
    query = "What is the capital of France?"
    request = QueryRequest(query=query, mode=GenerationMode.SWARM, num_agents=20)
    route = route_query(request, classify_query(query))
    assert route.mode == GenerationMode.SWARM
    assert route.num_agents == 20
