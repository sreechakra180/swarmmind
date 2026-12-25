"""Short-term conversation context management."""

from __future__ import annotations

import time
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class ShortTermMemory:
    """Manages conversation context window.

    Maintains a sliding window of recent messages for context injection.
    Uses a simple deque-like structure with token counting.
    """

    def __init__(self, max_messages: int = 50, max_tokens: int = 8000) -> None:
        self._max_messages = max_messages
        self._max_tokens = max_tokens
        self._messages: list[dict[str, Any]] = []
        self._total_tokens: int = 0

    async def add(self, role: str, content: str, metadata: dict | None = None) -> None:
        """Add a message to short-term memory."""
        approx_tokens = len(content.split()) * 1.3  # rough estimate

        entry = {
            "role": role,
            "content": content,
            "metadata": metadata or {},
            "timestamp": time.time(),
            "tokens": int(approx_tokens),
        }

        self._messages.append(entry)
        self._total_tokens += int(approx_tokens)

        # Evict oldest if over limits
        while (
            len(self._messages) > self._max_messages
            or self._total_tokens > self._max_tokens
        ) and len(self._messages) > 1:
            removed = self._messages.pop(0)
            self._total_tokens -= removed.get("tokens", 0)

    async def get_context(
        self,
        max_messages: int | None = None,
        include_metadata: bool = False,
    ) -> list[dict[str, str]]:
        """Get recent messages as context for generation."""
        msgs = self._messages[-(max_messages or self._max_messages) :]
        if include_metadata:
            return [{"role": m["role"], "content": m["content"], **m.get("metadata", {})} for m in msgs]
        return [{"role": m["role"], "content": m["content"]} for m in msgs]

    async def get_summary(self) -> str:
        """Generate a brief summary of the conversation context."""
        if not self._messages:
            return "No conversation history."

        recent = self._messages[-10:]
        parts = []
        for msg in recent:
            role = msg["role"].capitalize()
            content = msg["content"][:150]
            parts.append(f"{role}: {content}")
        return "\n".join(parts)

    async def clear(self) -> None:
        """Clear all short-term memory."""
        self._messages.clear()
        self._total_tokens = 0

    @property
    def size(self) -> int:
        return len(self._messages)

    @property
    def token_count(self) -> int:
        return self._total_tokens
