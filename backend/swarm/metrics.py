"""Swarm-specific metrics for monitoring and analysis."""

from __future__ import annotations

import math
from typing import Any

from backend.swarm.agent import SwarmAgent
from backend.core.models import AgentMessage, SimulationResult


def compute_polarization(agents: list[SwarmAgent]) -> float:
    """Measure how polarized the agent population is (0 = uniform, 1 = extremes)."""
    if not agents:
        return 0.0

    sentiments = [a.emotional_state.get("confidence", 0.5) for a in agents]
    mean = sum(sentiments) / len(sentiments)
    variance = sum((s - mean) ** 2 for s in sentiments) / len(sentiments)
    return min(1.0, math.sqrt(variance) * 3)  # scale to 0-1


def compute_cluster_coefficient(agents: list[SwarmAgent]) -> float:
    """Compute the clustering coefficient of the alliance network."""
    if len(agents) < 3:
        return 0.0

    agent_map = {a.id: a for a in agents}
    triangles = 0
    possible_triangles = 0

    for agent in agents:
        allies = list(agent.alliances)
        if len(allies) < 2:
            continue
        for i in range(len(allies)):
            for j in range(i + 1, len(allies)):
                possible_triangles += 1
                ally_a = agent_map.get(allies[i])
                ally_b = agent_map.get(allies[j])
                if ally_a and ally_b and allies[j] in ally_a.alliances:
                    triangles += 1

    if possible_triangles == 0:
        return 0.0
    return triangles / possible_triangles


def compute_diversity_index(agents: list[SwarmAgent]) -> float:
    """Compute role diversity using Shannon entropy."""
    from collections import Counter

    role_counts = Counter(a.role.value for a in agents)
    total = len(agents)
    if total == 0:
        return 0.0

    entropy = 0.0
    for count in role_counts.values():
        p = count / total
        if p > 0:
            entropy -= p * math.log2(p)

    # Normalize by max entropy (uniform distribution)
    max_entropy = math.log2(len(role_counts)) if len(role_counts) > 1 else 1.0
    return entropy / max_entropy if max_entropy > 0 else 0.0


def compute_engagement_score(messages: list[AgentMessage], num_agents: int) -> float:
    """Measure how engaged agents are (message distribution evenness)."""
    if not messages or num_agents == 0:
        return 0.0

    from collections import Counter
    msg_counts = Counter(m.agent_id for m in messages)
    participating = len(msg_counts)

    # Participation rate
    participation = participating / num_agents

    # Evenness of distribution
    if participating < 2:
        return participation

    counts = list(msg_counts.values())
    mean_count = sum(counts) / len(counts)
    variance = sum((c - mean_count) ** 2 for c in counts) / len(counts)
    cv = math.sqrt(variance) / mean_count if mean_count > 0 else 1.0
    evenness = max(0.0, 1.0 - cv)

    return participation * 0.5 + evenness * 0.5


def compute_convergence_rate(rounds_consensus: list[float]) -> float:
    """Measure how quickly consensus converges (0 = slow, 1 = fast)."""
    if len(rounds_consensus) < 2:
        return 0.0

    # Compute area under the consensus curve (normalized)
    max_possible = len(rounds_consensus)
    area = sum(rounds_consensus) / max_possible if max_possible > 0 else 0.0

    # Also check if consensus is monotonically increasing
    monotonic_bonus = 0.0
    if all(rounds_consensus[i] <= rounds_consensus[i + 1] for i in range(len(rounds_consensus) - 1)):
        monotonic_bonus = 0.2

    return min(1.0, area + monotonic_bonus)


def generate_simulation_report(sim_result: SimulationResult) -> dict[str, Any]:
    """Generate a comprehensive report from a simulation result."""
    agents = [
        SwarmAgent.__new__(SwarmAgent)
        for _ in sim_result.agent_states
    ]
    # Reconstruct agents from states for metric computation
    for agent, state in zip(agents, sim_result.agent_states):
        agent.id = state.id
        agent.role = state.role
        agent.personality = state.personality
        agent.bias_vector = state.bias_vector
        agent.expertise_domains = state.expertise_domains
        agent.emotional_state = state.emotional_state
        agent.influence_score = state.influence_score
        agent.messages = state.messages
        agent.alliances = set(state.alliances)

    all_messages = []
    for round_result in sim_result.rounds:
        all_messages.extend(round_result.messages)

    consensus_history = [r.consensus_score for r in sim_result.rounds]

    return {
        "simulation_id": sim_result.id,
        "query": sim_result.query,
        "status": sim_result.status.value,
        "num_agents": sim_result.num_agents,
        "completed_rounds": sim_result.completed_rounds,
        "final_consensus": sim_result.final_consensus,
        "metrics": {
            "polarization": compute_polarization(agents),
            "cluster_coefficient": compute_cluster_coefficient(agents),
            "diversity_index": compute_diversity_index(agents),
            "engagement_score": compute_engagement_score(all_messages, sim_result.num_agents),
            "convergence_rate": compute_convergence_rate(consensus_history),
        },
        "consensus_history": consensus_history,
        "consensus_answer": sim_result.consensus_answer,
        "dominant_topics": sim_result.rounds[-1].dominant_topics if sim_result.rounds else [],
        "emotional_climate": sim_result.rounds[-1].emotional_climate if sim_result.rounds else {},
    }
