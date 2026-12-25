"""Direct LLM generation without retrieval or swarm augmentation."""

from __future__ import annotations

from typing import Any

import structlog

from backend.generation.base import BaseGenerator
from backend.generation.prompt_templates import format_direct_prompt

logger = structlog.get_logger(__name__)


class DirectGenerator(BaseGenerator):
    """Generates responses using direct LLM inference without augmentation."""

    async def generate(
        self,
        prompt: str,
        context: list[str] | None = None,
        **kwargs: Any,
    ) -> str:
        """Generate a direct response from the LLM."""
        system, user_prompt = format_direct_prompt(prompt)

        logger.info("direct_generation")

        response = await self.llm.complete(
            prompt=user_prompt,
            system=system,
            temperature=kwargs.get("temperature", 0.7),
        )

        return response
