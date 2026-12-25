"""Agent class with personality, bias, expertise, and emotional state."""

from __future__ import annotations

import random
import uuid
from typing import Any

from backend.core.models import AgentRole, AgentState


# ── Role configurations ───────────────────────────────────────────────────

_ROLE_CONFIGS: dict[AgentRole, dict[str, Any]] = {
    AgentRole.ANALYST: {
        "personality": {"analytical": 0.9, "openness": 0.6, "agreeableness": 0.5, "confidence": 0.7},
        "expertise": ["data_analysis", "logic", "statistics", "research"],
        "base_influence": 0.7,
        "debate_style": "evidence-based",
    },
    AgentRole.CRITIC: {
        "personality": {"analytical": 0.8, "openness": 0.4, "agreeableness": 0.3, "confidence": 0.8},
        "expertise": ["critical_thinking", "fallacy_detection", "counter_arguments"],
        "base_influence": 0.6,
        "debate_style": "adversarial",
    },
    AgentRole.CREATIVE: {
        "personality": {"analytical": 0.4, "openness": 0.95, "agreeableness": 0.7, "confidence": 0.6},
        "expertise": ["brainstorming", "metaphor", "storytelling", "innovation"],
        "base_influence": 0.5,
        "debate_style": "exploratory",
    },
    AgentRole.EXPERT: {
        "personality": {"analytical": 0.85, "openness": 0.5, "agreeableness": 0.6, "confidence": 0.9},
        "expertise": ["domain_knowledge", "technical_depth", "best_practices"],
        "base_influence": 0.8,
        "debate_style": "authoritative",
    },
    AgentRole.MODERATOR: {
        "personality": {"analytical": 0.7, "openness": 0.7, "agreeableness": 0.9, "confidence": 0.6},
        "expertise": ["mediation", "summarization", "conflict_resolution"],
        "base_influence": 0.9,
        "debate_style": "balanced",
    },
    AgentRole.CONTRARIAN: {
        "personality": {"analytical": 0.7, "openness": 0.6, "agreeableness": 0.2, "confidence": 0.85},
        "expertise": ["devils_advocate", "edge_cases", "assumptions_challenge"],
        "base_influence": 0.5,
        "debate_style": "provocative",
    },
}


class SwarmAgent:
    """An intelligent agent with personality, emotional state, and memory.

    Each agent has:
    - Personality traits (OCEAN-like)
    - Bias vector (multidimensional preference)
    - Expertise domains
    - Emotional state that evolves during simulation
    - Influence score that grows/shrinks based on interactions
    """

    def __init__(
        self,
        role: AgentRole | None = None,
        custom_personality: dict[str, float] | None = None,
        custom_expertise: list[str] | None = None,
    ) -> None:
        self.id = str(uuid.uuid4())[:8]
        self.role = role or random.choice(list(AgentRole))

        config = _ROLE_CONFIGS[self.role]

        # Personality: merge defaults with custom overrides
        self.personality: dict[str, float] = dict(config["personality"])
        if custom_personality:
            self.personality.update(custom_personality)
        # Add noise to make each agent unique
        for trait in self.personality:
            self.personality[trait] = max(0.0, min(1.0,
                self.personality[trait] + random.gauss(0, 0.08)
            ))

        # Bias vector: 5-dimensional (conservative↔progressive, practical↔theoretical, etc.)
        self.bias_vector: list[float] = [random.gauss(0, 0.3) for _ in range(5)]

        # Expertise
        self.expertise_domains: list[str] = list(config["expertise"])
        if custom_expertise:
            self.expertise_domains.extend(custom_expertise)

        # Emotional state
        self.emotional_state: dict[str, float] = {
            "confidence": 0.5 + random.gauss(0, 0.1),
            "frustration": 0.0,
            "excitement": 0.3 + random.gauss(0, 0.1),
            "empathy": self.personality.get("agreeableness", 0.5),
        }

        # Influence and social
        self.influence_score: float = config["base_influence"] + random.gauss(0, 0.05)
        self.debate_style: str = config["debate_style"]

        # Memory
        self.messages: list[str] = []
        self.received_messages: list[str] = []
        self.alliances: set[str] = set()
        self.opponents: set[str] = set()

    def to_state(self) -> AgentState:
        """Convert to serializable AgentState."""
        return AgentState(
            id=self.id,
            role=self.role,
            personality=self.personality,
            bias_vector=self.bias_vector,
            expertise_domains=self.expertise_domains,
            emotional_state=self.emotional_state,
            influence_score=self.influence_score,
            messages=self.messages[-5:],  # last 5 messages
            alliances=list(self.alliances),
        )

    def update_emotion(self, event_type: str, intensity: float = 0.1) -> None:
        """Update emotional state based on an event."""
        if event_type == "agreed_with":
            self.emotional_state["confidence"] = min(1.0, self.emotional_state["confidence"] + intensity)
            self.emotional_state["excitement"] = min(1.0, self.emotional_state["excitement"] + intensity * 0.5)
            self.emotional_state["frustration"] = max(0.0, self.emotional_state["frustration"] - intensity)
        elif event_type == "disagreed_with":
            self.emotional_state["frustration"] = min(1.0, self.emotional_state["frustration"] + intensity)
            self.emotional_state["confidence"] = max(0.0, self.emotional_state["confidence"] - intensity * 0.3)
        elif event_type == "ignored":
            self.emotional_state["frustration"] = min(1.0, self.emotional_state["frustration"] + intensity * 0.5)
            self.emotional_state["confidence"] = max(0.0, self.emotional_state["confidence"] - intensity * 0.5)
        elif event_type == "influential":
            self.emotional_state["confidence"] = min(1.0, self.emotional_state["confidence"] + intensity * 2)
            self.emotional_state["excitement"] = min(1.0, self.emotional_state["excitement"] + intensity)
        elif event_type == "new_info":
            self.emotional_state["excitement"] = min(1.0, self.emotional_state["excitement"] + intensity)
            # High openness → more excited by new info
            if self.personality.get("openness", 0.5) > 0.7:
                self.emotional_state["excitement"] = min(1.0, self.emotional_state["excitement"] + intensity)

        # Decay frustration over time
        self.emotional_state["frustration"] = max(0.0, self.emotional_state["frustration"] - 0.02)

    def update_influence(self, delta: float) -> None:
        """Update influence score (clamped to 0-1)."""
        self.influence_score = max(0.0, min(1.0, self.influence_score + delta))

    def form_alliance(self, other_id: str) -> None:
        """Form an alliance with another agent."""
        self.alliances.add(other_id)
        self.opponents.discard(other_id)
        self.update_emotion("agreed_with", 0.05)

    def add_opponent(self, other_id: str) -> None:
        """Mark another agent as an opponent."""
        self.opponents.add(other_id)
        self.alliances.discard(other_id)

    def compute_similarity(self, other: SwarmAgent) -> float:
        """Compute similarity with another agent based on bias vectors."""
        if not self.bias_vector or not other.bias_vector:
            return 0.0
        dot = sum(a * b for a, b in zip(self.bias_vector, other.bias_vector))
        norm_a = sum(a ** 2 for a in self.bias_vector) ** 0.5
        norm_b = sum(b ** 2 for b in other.bias_vector) ** 0.5
        if norm_a * norm_b < 1e-9:
            return 0.0
        return dot / (norm_a * norm_b)

    @classmethod
    def create_population(
        cls,
        num_agents: int,
        role_distribution: dict[AgentRole, float] | None = None,
    ) -> list[SwarmAgent]:
        """Create a diverse population of agents."""
        if role_distribution is None:
            role_distribution = {
                AgentRole.ANALYST: 0.25,
                AgentRole.CRITIC: 0.15,
                AgentRole.CREATIVE: 0.20,
                AgentRole.EXPERT: 0.20,
                AgentRole.MODERATOR: 0.10,
                AgentRole.CONTRARIAN: 0.10,
            }

        agents: list[SwarmAgent] = []
        for role, fraction in role_distribution.items():
            count = max(1, int(num_agents * fraction))
            for _ in range(count):
                agents.append(cls(role=role))

        # Trim or pad to exact count
        while len(agents) > num_agents:
            agents.pop()
        while len(agents) < num_agents:
            agents.append(cls())

        random.shuffle(agents)
        return agents
