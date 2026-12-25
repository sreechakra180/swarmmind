"""Per-agent memory stores for swarm agents.

Each agent maintains a private memory that persists across simulations,
recording interactions, learned patterns, and behavioral adjustments.
Memory influences future agent behavior through personality drift and
expertise reinforcement.
"""

from __future__ import annotations

import time
import structlog
from typing import Any

from backend.memory.long_term import LongTermMemory

logger = structlog.get_logger(__name__)


class AgentMemory:
    """Per-agent memory store that persists across simulations.

    Stores three types of memories:
    1. Interaction memories - past debates, who they agreed/disagreed with
    2. Pattern memories - learned behavioral patterns (when to defer, when to push)
    3. Knowledge memories - facts/concepts encountered during simulations

    Memory influences behavior through:
    - Personality trait adjustments (drift toward successful patterns)
    - Alliance history (remember who to trust)
    - Confidence calibration (track prediction accuracy)
    """

    def __init__(
        self,
        agent_id: str,
        agent_role: str,
        long_term_store: LongTermMemory | None = None,
    ) -> None:
        self.agent_id = agent_id
        self.agent_role = agent_role
        self._store = long_term_store

        # In-memory fast cache (per-session)
        self._interaction_log: list[dict] = []
        self._pattern_cache: dict[str, float] = {}
        self._alliance_scores: dict[str, float] = {}  # agent_id -> trust score
        self._confidence_history: list[float] = []

    async def record_interaction(
        self,
        simulation_id: str,
        round_num: int,
        topic: str,
        message: str,
        stance: str,
        reactions: dict[str, Any] | None = None,
    ) -> None:
        """Record an interaction from a simulation round.

        Args:
            simulation_id: ID of the simulation
            round_num: Current round number
            topic: Discussion topic/query
            message: The agent's message
            stance: The stance taken (support, oppose, etc.)
            reactions: How other agents reacted (agreements, disagreements)
        """
        entry = {
            "simulation_id": simulation_id,
            "round": round_num,
            "topic": topic,
            "message": message[:500],  # truncate for storage
            "stance": stance,
            "reactions": reactions or {},
            "timestamp": time.time(),
        }

        self._interaction_log.append(entry)

        # Update alliance scores based on reactions
        if reactions:
            for agent_id in reactions.get("agreements", []):
                self._alliance_scores[agent_id] = min(
                    1.0, self._alliance_scores.get(agent_id, 0.0) + 0.1
                )
            for agent_id in reactions.get("disagreements", []):
                self._alliance_scores[agent_id] = max(
                    -1.0, self._alliance_scores.get(agent_id, 0.0) - 0.05
                )

        # Store in long-term memory for cross-simulation persistence
        if self._store:
            await self._store.store(
                content=f"[{self.agent_role}] Round {round_num}: {stance} on {topic}. {message[:200]}",
                memory_type="interaction",
                importance=0.4,
                source=f"agent:{self.agent_id}",
                tags=[self.agent_role, stance, simulation_id],
            )

        logger.debug(
            "agent_interaction_recorded",
            agent=self.agent_id,
            round=round_num,
            stance=stance,
        )

    async def record_pattern(
        self,
        pattern_name: str,
        success_rate: float,
        context: str = "",
    ) -> None:
        """Record a learned behavioral pattern.

        Args:
            pattern_name: Identifier for the pattern
            success_rate: How successful this pattern was (0-1)
            context: When/where this pattern applies
        """
        # Update running average
        current = self._pattern_cache.get(pattern_name, 0.5)
        self._pattern_cache[pattern_name] = current * 0.7 + success_rate * 0.3

        if self._store:
            await self._store.store(
                content=f"Pattern '{pattern_name}' has {success_rate:.0%} success rate in {context}",
                memory_type="pattern",
                importance=0.6,
                source=f"agent:{self.agent_id}",
                tags=[self.agent_role, pattern_name],
            )

    async def record_confidence(self, predicted_outcome: float, actual_outcome: float) -> None:
        """Track calibration of confidence predictions."""
        error = abs(predicted_outcome - actual_outcome)
        self._confidence_history.append(error)

        # Keep only recent history
        if len(self._confidence_history) > 100:
            self._confidence_history = self._confidence_history[-100:]

    def get_trusted_allies(self, min_trust: float = 0.3) -> list[str]:
        """Get agents with high trust scores."""
        return [
            agent_id
            for agent_id, score in self._alliance_scores.items()
            if score >= min_trust
        ]

    def get_distrusted_agents(self, threshold: float = -0.3) -> list[str]:
        """Get agents with low trust scores."""
        return [
            agent_id
            for agent_id, score in self._alliance_scores.items()
            if score <= threshold
        ]

    def get_confidence_calibration(self) -> float:
        """Get average calibration error (lower = better calibrated)."""
        if not self._confidence_history:
            return 0.5  # neutral
        return sum(self._confidence_history) / len(self._confidence_history)

    def get_preferred_stances(self) -> dict[str, float]:
        """Get stance success rates to inform future behavior."""
        return dict(self._pattern_cache)

    async def recall_relevant(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[dict]:
        """Recall memories relevant to the current context."""
        if not self._store:
            return []

        return await self._store.recall(
            query=query,
            top_k=top_k,
        )

    def get_personality_drift(self) -> dict[str, float]:
        """Compute personality trait adjustments based on experience.

        Agents who consistently succeed with certain stances will
        drift toward those behaviors.
        """
        drift: dict[str, float] = {}

        # Analyze alliance patterns
        positive_alliances = sum(1 for s in self._alliance_scores.values() if s > 0.3)
        negative_alliances = sum(1 for s in self._alliance_scores.values() if s < -0.3)

        if positive_alliances > negative_alliances:
            drift["agreeableness"] = 0.05  # slightly more agreeable
        elif negative_alliances > positive_alliances:
            drift["agreeableness"] = -0.05

        # Analyze confidence calibration
        calibration = self.get_confidence_calibration()
        if calibration < 0.3:  # well-calibrated
            drift["confidence"] = 0.03
        elif calibration > 0.7:  # poorly calibrated
            drift["confidence"] = -0.03

        # Analyze pattern success
        stance_patterns = {
            k: v for k, v in self._pattern_cache.items()
            if k in ("support", "oppose", "critique", "propose", "synthesize")
        }
        if stance_patterns:
            best_stance = max(stance_patterns, key=stance_patterns.get)
            if best_stance in ("propose", "reimagine"):
                drift["openness"] = 0.03
            elif best_stance in ("critique", "oppose"):
                drift["openness"] = -0.02

        return drift

    def get_summary(self) -> dict:
        """Get a summary of this agent's memory state."""
        return {
            "agent_id": self.agent_id,
            "agent_role": self.agent_role,
            "total_interactions": len(self._interaction_log),
            "alliance_count": len(self._alliance_scores),
            "trusted_allies": len(self.get_trusted_allies()),
            "distrusted_agents": len(self.get_distrusted_agents()),
            "learned_patterns": len(self._pattern_cache),
            "confidence_calibration": self.get_confidence_calibration(),
            "personality_drift": self.get_personality_drift(),
        }

    def clear_session_memory(self) -> None:
        """Clear in-memory session data (long-term store persists)."""
        self._interaction_log.clear()
        self._pattern_cache.clear()
        self._alliance_scores.clear()
        self._confidence_history.clear()


class AgentMemoryManager:
    """Manages memory stores for all agents in the system."""

    def __init__(self, long_term_store: LongTermMemory | None = None) -> None:
        self._store = long_term_store
        self._memories: dict[str, AgentMemory] = {}

    def get_or_create(self, agent_id: str, agent_role: str) -> AgentMemory:
        """Get or create a memory store for an agent."""
        if agent_id not in self._memories:
            self._memories[agent_id] = AgentMemory(
                agent_id=agent_id,
                agent_role=agent_role,
                long_term_store=self._store,
            )
        return self._memories[agent_id]

    def get_all_summaries(self) -> list[dict]:
        """Get summaries for all tracked agents."""
        return [mem.get_summary() for mem in self._memories.values()]

    def clear_all_sessions(self) -> None:
        """Clear session memory for all agents."""
        for mem in self._memories.values():
            mem.clear_session_memory()


# Module-level singleton
_manager: AgentMemoryManager | None = None


def get_agent_memory_manager() -> AgentMemoryManager:
    """Get the global agent memory manager."""
    global _manager
    if _manager is None:
        _manager = AgentMemoryManager()
    return _manager
