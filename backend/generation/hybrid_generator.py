"""Hybrid generator combining RAG context with swarm consensus."""

from __future__ import annotations

from typing import Any

import structlog

from backend.generation.base import BaseGenerator
from backend.generation.prompt_templates import format_hybrid_prompt

logger = structlog.get_logger(__name__)


class HybridGenerator(BaseGenerator):
    """Generates responses by combining retrieved context and swarm simulation."""

    async def generate(
        self,
        prompt: str,
        context: list[str] | None = None,
        swarm_consensus: str = "",
        consensus_score: float = 0.0,
        **kwargs: Any,
    ) -> str:
        """Generate a hybrid response combining RAG and swarm results."""
        system, user_prompt = format_hybrid_prompt(
            query=prompt,
            context=context or [],
            swarm_consensus=swarm_consensus,
            consensus=consensus_score,
        )

        logger.info("hybrid_generation", context_chunks=len(context or []), consensus=consensus_score)

        response = await self.llm.complete(
            prompt=user_prompt,
            system=system,
            temperature=kwargs.get("temperature", 0.5),
        )

        return response
