"""RAG-grounded generation using retrieved context."""

from __future__ import annotations

from typing import Any

import structlog

from backend.generation.base import BaseGenerator
from backend.generation.prompt_templates import format_rag_prompt

logger = structlog.get_logger(__name__)


class RAGGenerator(BaseGenerator):
    """Generates responses grounded in retrieved context documents."""

    async def generate(
        self,
        prompt: str,
        context: list[str] | None = None,
        **kwargs: Any,
    ) -> str:
        """Generate a RAG-grounded response."""
        system, user_prompt = format_rag_prompt(prompt, context or [])

        logger.info("rag_generation", context_chunks=len(context or []))

        response = await self.llm.complete(
            prompt=user_prompt,
            system=system,
            temperature=kwargs.get("temperature", 0.3),  # lower temp for factual
        )

        return response
