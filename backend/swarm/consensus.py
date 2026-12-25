"""Consensus aggregation algorithms for swarm simulation."""

from __future__ import annotations

import math
from collections import Counter
from typing import Any

from backend.swarm.agent import SwarmAgent
from backend.core.models import AgentMessage


def compute_consensus_score(
    agents: list[SwarmAgent],
    messages: list[AgentMessage],
) -> float:
    """Compute overall consensus score (0 = total disagreement, 1 = full agreement).

    Uses three signals:
    1. Sentiment convergence (are sentiments clustering?)
    2. Alliance density (are agents forming large alliance clusters?)
    3. Message convergence (are messages becoming more similar?)
    """
    if not messages:
        return 0.0

    # 1. Sentiment convergence
    sentiments = [m.sentiment for m in messages]
    if len(sentiments) < 2:
        sentiment_score = 0.5
    else:
        mean = sum(sentiments) / len(sentiments)
        variance = sum((s - mean) ** 2 for s in sentiments) / len(sentiments)
        # Lower variance = higher consensus
        sentiment_score = max(0.0, 1.0 - math.sqrt(variance))

    # 2. Alliance density
    total_pairs = len(agents) * (len(agents) - 1) / 2 if len(agents) > 1 else 1
    alliance_count = sum(len(a.alliances) for a in agents) / 2  # undirected
    alliance_score = min(1.0, alliance_count / max(total_pairs * 0.3, 1))

    # 3. Influence-weighted agreement
    total_influence = sum(a.influence_score for a in agents) or 1.0
    weighted_sentiment = (
        sum(a.influence_score * a.emotional_state.get("confidence", 0.5) for a in agents)
        / total_influence
    )

    # Weighted combination
    consensus = (
        sentiment_score * 0.4
        + alliance_score * 0.3
        + weighted_sentiment * 0.3
    )

    return max(0.0, min(1.0, consensus))


def extract_consensus_answer(
    agents: list[SwarmAgent],
    messages: list[AgentMessage],
    query: str,
) -> str:
    """Extract a consensus answer from the simulation.

    Strategy:
    1. Weight messages by agent influence
    2. Identify dominant themes
    3. Build a synthesized answer
    """
    if not messages:
        return "No consensus reached."

    # Sort messages by influence-weighted importance
    agent_influence: dict[str, float] = {a.id: a.influence_score for a in agents}
    scored_messages = sorted(
        messages,
        key=lambda m: agent_influence.get(m.agent_id, 0.0) * (1.0 + abs(m.sentiment)),
        reverse=True,
    )

    # Extract key themes from top messages
    themes: list[str] = []
    for msg in scored_messages[:10]:
        # Extract the core assertion (skip openings)
        content = msg.content
        parts = content.split(", ", 1)
        if len(parts) > 1 and len(parts[1]) > 20:
            themes.append(parts[1][:200])
        elif len(content) > 20:
            themes.append(content[:200])

    if not themes:
        return "No clear consensus emerged from the discussion."

    # Build consensus from top themes
    consensus_parts = [
        f"After {max(m.round for m in messages)} rounds of discussion with {len(agents)} agents:",
    ]

    # Dominant view (highest influence agents)
    top_agents = sorted(agents, key=lambda a: a.influence_score, reverse=True)[:5]
    dominant_roles = Counter(a.role.value for a in top_agents)
    most_common_role = dominant_roles.most_common(1)[0][0] if dominant_roles else "analyst"

    consensus_parts.append(
        f"The predominant perspective (led by {most_common_role}-type agents) suggests:"
    )

    # Include top 3 themes
    for i, theme in enumerate(themes[:3], 1):
        consensus_parts.append(f"{i}. {theme}")

    # Note dissent if any
    negative_messages = [m for m in messages if m.sentiment < -0.3]
    if negative_messages:
        dissent_count = len(set(m.agent_id for m in negative_messages))
        consensus_parts.append(
            f"\nNote: {dissent_count} agents expressed significant dissent, "
            f"particularly regarding {negative_messages[0].content[:100]}..."
        )

    return " ".join(consensus_parts)


def identify_dominant_topics(messages: list[AgentMessage], top_n: int = 5) -> list[str]:
    """Extract dominant topics from messages using word frequency."""
    import re

    word_counts: Counter[str] = Counter()
    stop_words = {
        "the", "a", "an", "is", "are", "was", "were", "be", "been", "have", "has",
        "had", "do", "does", "did", "will", "would", "shall", "should", "may",
        "might", "must", "can", "could", "of", "in", "to", "for", "with", "on",
        "at", "from", "by", "about", "as", "into", "through", "during", "this",
        "that", "these", "those", "i", "me", "my", "we", "our", "you", "your",
        "he", "him", "his", "she", "her", "it", "its", "they", "them", "their",
        "and", "but", "or", "not", "so", "both", "each", "all", "any", "more",
        "most", "other", "some", "such", "no", "only", "own", "same", "than",
        "very", "just", "also", "well", "here", "there", "what", "which", "who",
        "when", "where", "how", "if", "then", "else", "while", "because", "since",
        "after", "before", "above", "below", "between", "under", "over", "out",
        "key", "let", "based", "looking", "however", "furthermore", "moreover",
    }

    for msg in messages:
        words = re.findall(r'\b[a-z]{4,}\b', msg.content.lower())
        for word in words:
            if word not in stop_words:
                word_counts[word] += 1

    return [word for word, _ in word_counts.most_common(top_n)]


def compute_emotional_climate(agents: list[SwarmAgent]) -> dict[str, float]:
    """Compute the average emotional state across all agents."""
    if not agents:
        return {"confidence": 0.0, "frustration": 0.0, "excitement": 0.0, "empathy": 0.0}

    emotions = ["confidence", "frustration", "excitement", "empathy"]
    result: dict[str, float] = {}

    for emotion in emotions:
        values = [a.emotional_state.get(emotion, 0.0) for a in agents]
        result[emotion] = sum(values) / len(values)

    return result
