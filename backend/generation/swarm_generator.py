"""Swarm-consensus generation that synthesizes simulation results."""

from __future__ import annotations

from typing import Any

import structlog

from backend.generation.base import BaseGenerator
from backend.generation.prompt_templates import format_swarm_prompt

logger = structlog.get_logger(__name__)


class SwarmGenerator(BaseGenerator):
    """Generates responses by synthesizing swarm simulation consensus."""

    async def generate(
        self,
        prompt: str,
        context: list[str] | None = None,
        swarm_consensus: str = "",
        num_agents: int = 100,
        rounds: int = 5,
        consensus_score: float = 0.0,
        themes: str = "",
        **kwargs: Any,
    ) -> str:
        """Generate a response from swarm consensus data."""
        system, user_prompt = format_swarm_prompt(
            query=prompt,
            swarm_consensus=swarm_consensus,
            num_agents=num_agents,
            rounds=rounds,
            consensus=consensus_score,
            themes=themes,
        )

        logger.info("swarm_generation", consensus=consensus_score, agents=num_agents)

        response = await self.llm.complete(
            prompt=user_prompt,
            system=system,
            temperature=kwargs.get("temperature", 0.5),
        )

        return response
