"""Dynamic routing logic that maps classifications to generation strategies."""

from __future__ import annotations

from typing import Any

import structlog

from backend.core.models import (
    GenerationMode,
    QueryClassification,
    QueryRequest,
    QueryType,
)

logger = structlog.get_logger(__name__)


class RouteDecision:
    """Encapsulates the routing decision for a query."""

    def __init__(
        self,
        mode: GenerationMode,
        num_agents: int,
        rounds: int,
        use_rag: bool,
        use_swarm: bool,
        rerank: bool,
        reasoning: str,
    ) -> None:
        self.mode = mode
        self.num_agents = num_agents
        self.rounds = rounds
        self.use_rag = use_rag
        self.use_swarm = use_swarm
        self.rerank = rerank
        self.reasoning = reasoning

    def __repr__(self) -> str:
        return (
            f"RouteDecision(mode={self.mode.value}, agents={self.num_agents}, "
            f"rounds={self.rounds}, rag={self.use_rag}, swarm={self.use_swarm})"
        )


# ── Mode-specific defaults ────────────────────────────────────────────────

_MODE_DEFAULTS: dict[GenerationMode, dict[str, Any]] = {
    GenerationMode.RAG: {
        "num_agents": 0,
        "rounds": 0,
        "use_rag": True,
        "use_swarm": False,
        "rerank": True,
    },
    GenerationMode.SWARM: {
        "num_agents": 100,
        "rounds": 5,
        "use_rag": False,
        "use_swarm": True,
        "rerank": False,
    },
    GenerationMode.HYBRID: {
        "num_agents": 50,
        "rounds": 3,
        "use_rag": True,
        "use_swarm": True,
        "rerank": True,
    },
    GenerationMode.DIRECT: {
        "num_agents": 0,
        "rounds": 0,
        "use_rag": False,
        "use_swarm": False,
        "rerank": False,
    },
}

# ── Query-type overrides ──────────────────────────────────────────────────

_TYPE_OVERRIDES: dict[QueryType, dict[str, Any]] = {
    QueryType.FACTUAL: {"num_agents": 30, "rounds": 3},
    QueryType.ANALYTICAL: {"num_agents": 80, "rounds": 5},
    QueryType.CREATIVE: {"num_agents": 150, "rounds": 7},
    QueryType.PROCEDURAL: {"num_agents": 40, "rounds": 3},
    QueryType.OPINION: {"num_agents": 120, "rounds": 5},
    QueryType.AMBIGUOUS: {"num_agents": 100, "rounds": 5},
}


def route_query(
    request: QueryRequest,
    classification: QueryClassification,
) -> RouteDecision:
    """Determine the generation strategy based on classification and request params.

    Merges defaults for the selected mode with query-type overrides and
    user-provided request parameters.
    """
    # Start with mode defaults
    mode = request.mode or classification.recommended_mode
    params = dict(_MODE_DEFAULTS[mode])

    # Apply query-type overrides (only for swarm-related params)
    type_overrides = _TYPE_OVERRIDES.get(classification.query_type, {})
    for key in ("num_agents", "rounds"):
        if key in type_overrides:
            params[key] = type_overrides[key]

    # User request takes highest priority
    if request.num_agents != 100:  # non-default
        params["num_agents"] = request.num_agents
    if request.rounds != 5:  # non-default
        params["rounds"] = request.rounds

    # For low-confidence classifications, bias toward hybrid
    if classification.confidence < 0.4 and mode == GenerationMode.DIRECT:
        mode = GenerationMode.HYBRID
        params = dict(_MODE_DEFAULTS[mode])

    reasoning = (
        f"Mode={mode.value} | QueryType={classification.query_type.value} "
        f"(conf={classification.confidence:.2f}) | "
        f"Agents={params['num_agents']} Rounds={params['rounds']} "
        f"RAG={params['use_rag']} Swarm={params['use_swarm']}"
    )

    logger.info("route_decision", mode=mode.value, query_type=classification.query_type.value, **params)

    return RouteDecision(
        mode=mode,
        num_agents=params["num_agents"],
        rounds=params["rounds"],
        use_rag=params["use_rag"],
        use_swarm=params["use_swarm"],
        rerank=params["rerank"],
        reasoning=reasoning,
    )
