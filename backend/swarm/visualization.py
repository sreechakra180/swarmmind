"""Generate visualization data structures for the frontend."""

from __future__ import annotations

from typing import Any

from backend.core.models import SimulationResult, AgentState


# ── Color mappings ─────────────────────────────────────────────────────────

_ROLE_COLORS: dict[str, str] = {
    "analyst": "#3B82F6",    # blue
    "critic": "#EF4444",     # red
    "creative": "#A855F7",   # purple
    "expert": "#F59E0B",     # amber
    "moderator": "#10B981",  # green
    "contrarian": "#F97316", # orange
}

_ROLE_SIZES: dict[str, int] = {
    "analyst": 12,
    "critic": 10,
    "creative": 11,
    "expert": 14,
    "moderator": 16,
    "contrarian": 10,
}


def build_force_graph_data(sim_result: SimulationResult) -> dict[str, Any]:
    """Build D3.js force-directed graph data from simulation result."""
    nodes = []
    for state in sim_result.agent_states:
        nodes.append({
            "id": state.id,
            "label": f"{state.role.value}_{state.id}",
            "role": state.role.value,
            "color": _ROLE_COLORS.get(state.role.value, "#6B7280"),
            "size": int(_ROLE_SIZES.get(state.role.value, 10) * (0.5 + state.influence_score)),
            "influence": state.influence_score,
            "confidence": state.emotional_state.get("confidence", 0.5),
            "frustration": state.emotional_state.get("frustration", 0.0),
            "excitement": state.emotional_state.get("excitement", 0.0),
            "alliances": len(state.alliances),
            "personality": state.personality,
        })

    edges = []
    edge_set: set[tuple[str, str]] = set()

    viz_data = sim_result.visualization_data or {}
    for edge in viz_data.get("edges", []):
        key = tuple(sorted([edge["source"], edge["target"]]))
        if key not in edge_set:
            edge_set.add(key)
            edges.append({
                "source": edge["source"],
                "target": edge["target"],
                "type": edge.get("type", "alliance"),
                "weight": edge.get("weight", 1.0),
                "color": "#10B981" if edge.get("type") == "alliance" else "#6B7280",
            })

    return {
        "nodes": nodes,
        "links": edges,
        "metadata": {
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "simulation_id": sim_result.id,
        },
    }


def build_consensus_timeline(sim_result: SimulationResult) -> dict[str, Any]:
    """Build consensus score timeline for charting."""
    rounds = []
    consensus_values = []
    topic_evolution = []

    for round_result in sim_result.rounds:
        rounds.append(round_result.round)
        consensus_values.append(round_result.consensus_score)
        topic_evolution.append(round_result.dominant_topics)

    return {
        "labels": [f"Round {r}" for r in rounds],
        "datasets": [
            {
                "label": "Consensus Score",
                "data": consensus_values,
                "borderColor": "#3B82F6",
                "backgroundColor": "rgba(59, 130, 246, 0.1)",
                "fill": True,
            }
        ],
        "topic_evolution": topic_evolution,
    }


def build_emotion_heatmap(sim_result: SimulationResult) -> dict[str, Any]:
    """Build agent emotion heatmap data."""
    emotions = ["confidence", "frustration", "excitement", "empathy"]
    rounds = list(range(1, sim_result.completed_rounds + 1))

    # Aggregate emotion by round
    data: list[list[float]] = []
    for round_result in sim_result.rounds:
        row: list[float] = []
        for emotion in emotions:
            values = [
                msg.sentiment if emotion == "confidence" else 0.0
                for msg in round_result.messages
            ]
            avg = sum(values) / len(values) if values else 0.0
            row.append(avg)
        data.append(row)

    return {
        "x_labels": emotions,
        "y_labels": [f"Round {r}" for r in rounds],
        "data": data,
    }


def build_agent_leaderboard(sim_result: SimulationResult, top_n: int = 10) -> list[dict[str, Any]]:
    """Build a ranked list of top agents by influence."""
    sorted_states = sorted(
        sim_result.agent_states,
        key=lambda s: s.influence_score,
        reverse=True,
    )[:top_n]

    return [
        {
            "rank": i + 1,
            "id": state.id,
            "role": state.role.value,
            "influence": round(state.influence_score, 3),
            "confidence": round(state.emotional_state.get("confidence", 0.0), 3),
            "alliances": len(state.alliances),
            "messages": len(state.messages),
        }
        for i, state in enumerate(sorted_states)
    ]
