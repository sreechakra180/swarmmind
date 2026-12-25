"""Agent behaviors: posting, debating, influencing, and consensus-seeking."""

from __future__ import annotations

import random
from typing import Any

from backend.swarm.agent import SwarmAgent
from backend.core.models import AgentMessage, AgentRole


def generate_post(
    agent: SwarmAgent,
    query: str,
    round_num: int,
    previous_messages: list[AgentMessage],
    rag_context: list[dict] | None = None,
) -> AgentMessage:
    """Generate an agent's post for the current round.

    The post content is shaped by:
    - Agent role and expertise
    - Emotional state
    - Previous messages (debate context)
    - RAG context if available
    """
    # Determine stance based on personality and previous messages
    stance = _determine_stance(agent, previous_messages)
    content = _craft_message(agent, query, stance, round_num, previous_messages, rag_context)

    # Identify agreement/disagreement targets
    agree_targets, disagree_targets = _identify_targets(agent, previous_messages)

    # Compute sentiment
    sentiment = _compute_sentiment(agent, stance)

    return AgentMessage(
        agent_id=agent.id,
        agent_role=agent.role,
        content=content,
        round=round_num,
        sentiment=sentiment,
        agreement_targets=agree_targets,
        disagreement_targets=disagree_targets,
    )


def _determine_stance(
    agent: SwarmAgent,
    previous_messages: list[AgentMessage],
) -> str:
    """Determine agent's stance based on personality and context."""
    # Contrarians tend to disagree with the majority
    if agent.role == AgentRole.CONTRARIAN:
        if previous_messages:
            # Find most common stance and oppose it
            sentiments = [m.sentiment for m in previous_messages[-10:]]
            avg_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0.0
            return "oppose" if avg_sentiment > 0 else "support"
        return "challenge"

    # Critics look for weaknesses
    if agent.role == AgentRole.CRITIC:
        return "critique" if random.random() > 0.3 else "support"

    # Creative agents propose alternatives
    if agent.role == AgentRole.CREATIVE:
        return random.choice(["propose", "expand", "reimagine"])

    # Experts provide authority
    if agent.role == AgentRole.EXPERT:
        return "authoritative"

    # Moderators seek balance
    if agent.role == AgentRole.MODERATOR:
        return "synthesize"

    # Analysts examine evidence
    if agent.role == AgentRole.ANALYST:
        return "analyze"

    return "consider"


def _craft_message(
    agent: SwarmAgent,
    query: str,
    stance: str,
    round_num: int,
    previous_messages: list[AgentMessage],
    rag_context: list[dict] | None = None,
) -> str:
    """Craft a message based on agent characteristics and stance."""
    # Build message components
    parts: list[str] = []

    # Opening based on role
    role_openings = {
        AgentRole.ANALYST: [
            "Looking at the data,",
            "From an analytical perspective,",
            "Examining the evidence,",
        ],
        AgentRole.CRITIC: [
            "I need to challenge this assumption—",
            "There's a critical flaw here:",
            "Let me play devil's advocate:",
        ],
        AgentRole.CREATIVE: [
            "What if we think about this differently?",
            "Here's a novel angle:",
            "Let me propose an alternative framing:",
        ],
        AgentRole.EXPERT: [
            "Based on domain expertise,",
            "The established understanding suggests",
            "From a technical standpoint,",
        ],
        AgentRole.MODERATOR: [
            "Let me synthesize the viewpoints so far:",
            "I see merit in multiple perspectives here.",
            "Bridging the different views,",
        ],
        AgentRole.CONTRARIAN: [
            "I respectfully disagree with the prevailing view.",
            "Let me push back on this:",
            "The consensus here may be premature:",
        ],
    }

    opening = random.choice(role_openings.get(agent.role, [""]))
    parts.append(opening)

    # Core content based on stance and expertise
    expertise_area = random.choice(agent.expertise_domains) if agent.expertise_domains else "general"
    confidence = agent.emotional_state.get("confidence", 0.5)

    stance_content = {
        "oppose": f"the current direction overlooks key {expertise_area} considerations",
        "challenge": f"we should examine the underlying {expertise_area} assumptions more carefully",
        "support": f"this aligns well with {expertise_area} principles",
        "critique": f"while partially valid, there are {expertise_area} gaps to address",
        "propose": f"an alternative approach grounded in {expertise_area} could yield better results",
        "expand": f"we can extend this by incorporating {expertise_area} insights",
        "reimagine": f"reframing through the lens of {expertise_area} opens new possibilities",
        "authoritative": f"the established {expertise_area} literature supports this direction",
        "synthesize": f"the various {expertise_area} perspectives here can be reconciled",
        "analyze": f"systematic {expertise_area} analysis reveals several important patterns",
        "consider": f"from a {expertise_area} standpoint, this deserves careful consideration",
    }

    parts.append(stance_content.get(stance, f"regarding {expertise_area}, this is worth examining"))

    # Add RAG context reference if available
    if rag_context and random.random() > 0.5:
        ctx = random.choice(rag_context)
        source = ctx.get("source", "knowledge base")
        parts.append(f"This is supported by evidence from {source}.")

    # Add nuance based on round (later rounds → more nuanced)
    if round_num > 2:
        nuance_options = [
            "Having considered the discussion so far,",
            "Building on the points raised,",
            "Taking into account the evolving perspectives,",
        ]
        parts.append(random.choice(nuance_options))
        if confidence > 0.7:
            parts.append("I remain confident in this assessment.")
        else:
            parts.append("though I acknowledge some uncertainty here.")

    # Add emotional coloring
    frustration = agent.emotional_state.get("frustration", 0.0)
    if frustration > 0.6:
        parts.append("I feel this discussion is not adequately addressing the core issues.")
    elif agent.emotional_state.get("excitement", 0.0) > 0.7:
        parts.append("This is a genuinely exciting direction to explore!")

    return " ".join(parts)


def _identify_targets(
    agent: SwarmAgent,
    previous_messages: list[AgentMessage],
) -> tuple[list[str], list[str]]:
    """Identify which agents to agree/disagree with based on content similarity."""
    agree_targets: list[str] = []
    disagree_targets: list[str] = []

    if not previous_messages:
        return agree_targets, disagree_targets

    # Agents with similar personality traits → more likely to agree
    for msg in previous_messages[-10:]:
        if msg.agent_id == agent.id:
            continue

        # Simple heuristic: role-based alignment
        aligned_roles = {
            AgentRole.ANALYST: {AgentRole.EXPERT, AgentRole.ANALYST},
            AgentRole.CRITIC: {AgentRole.CONTRARIAN},
            AgentRole.CREATIVE: {AgentRole.MODERATOR},
            AgentRole.EXPERT: {AgentRole.ANALYST},
            AgentRole.MODERATOR: {AgentRole.CREATIVE, AgentRole.EXPERT},
            AgentRole.CONTRARIAN: {AgentRole.CRITIC},
        }

        if msg.agent_role in aligned_roles.get(agent.role, set()):
            if random.random() > 0.4:
                agree_targets.append(msg.agent_id)
        else:
            if random.random() > 0.7:
                disagree_targets.append(msg.agent_id)

    return agree_targets[:3], disagree_targets[:2]


def _compute_sentiment(agent: SwarmAgent, stance: str) -> float:
    """Compute a sentiment score from -1 (negative) to 1 (positive)."""
    base = {
        "oppose": -0.6,
        "challenge": -0.3,
        "support": 0.6,
        "critique": -0.2,
        "propose": 0.3,
        "expand": 0.4,
        "reimagine": 0.5,
        "authoritative": 0.5,
        "synthesize": 0.3,
        "analyze": 0.1,
        "consider": 0.0,
    }.get(stance, 0.0)

    # Modify by emotional state
    confidence_mod = (agent.emotional_state.get("confidence", 0.5) - 0.5) * 0.3
    frustration_mod = -agent.emotional_state.get("frustration", 0.0) * 0.2

    return max(-1.0, min(1.0, base + confidence_mod + frustration_mod))


def apply_influence(
    agents: list[SwarmAgent],
    messages: list[AgentMessage],
) -> None:
    """Apply social influence effects after a round.

    Agents who are agreed with gain influence.
    Agents who are consistently disagreed with lose influence.
    """
    # Count agreements and disagreements received
    agree_counts: dict[str, int] = {}
    disagree_counts: dict[str, int] = {}

    for msg in messages:
        for target in msg.agreement_targets:
            agree_counts[target] = agree_counts.get(target, 0) + 1
        for target in msg.disagreement_targets:
            disagree_counts[target] = disagree_counts.get(target, 0) + 1

    agent_map = {a.id: a for a in agents}

    for agent_id, count in agree_counts.items():
        agent = agent_map.get(agent_id)
        if agent:
            delta = count * 0.02
            agent.update_influence(delta)
            agent.update_emotion("agreed_with", delta)

    for agent_id, count in disagree_counts.items():
        agent = agent_map.get(agent_id)
        if agent:
            delta = count * 0.015
            agent.update_influence(-delta)
            agent.update_emotion("disagreed_with", delta)

    # Form alliances between frequently agreeing agents
    for msg in messages:
        agent = agent_map.get(msg.agent_id)
        if agent:
            for target_id in msg.agreement_targets:
                if target_id in agent_map:
                    agent.form_alliance(target_id)
                    agent_map[target_id].form_alliance(agent.id)


def update_bias_vectors(agents: list[SwarmAgent], messages: list[AgentMessage]) -> None:
    """Update agent bias vectors based on social influence.

    Agents drift toward the average bias of their allies and away from opponents.
    """
    agent_map = {a.id: a for a in agents}

    for agent in agents:
        if not agent.alliances:
            continue

        # Compute average bias of allies
        ally_biases: list[list[float]] = []
        for ally_id in agent.alliances:
            ally = agent_map.get(ally_id)
            if ally:
                ally_biases.append(ally.bias_vector)

        if not ally_biases:
            continue

        # Drift toward ally average (weighted by personality)
        conformity = 1.0 - agent.personality.get("openness", 0.5)  # less open = more conformist
        drift_strength = 0.05 * conformity

        avg_bias = [
            sum(b[i] for b in ally_biases) / len(ally_biases)
            for i in range(len(agent.bias_vector))
        ]

        agent.bias_vector = [
            current + (avg - current) * drift_strength
            for current, avg in zip(agent.bias_vector, avg_bias)
        ]
