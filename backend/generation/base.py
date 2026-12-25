"""Base generator interface and LLM client abstraction."""

from __future__ import annotations

import abc
from typing import Any

import httpx
import structlog

from backend.config import get_settings

logger = structlog.get_logger(__name__)


class LLMClient:
    """OpenAI-compatible API client for LLM inference."""

    def __init__(self) -> None:
        settings = get_settings()
        self._api_base = settings.llm_api_base.rstrip("/")
        self._api_key = settings.llm_api_key
        self._model = settings.llm_model
        self._temperature = settings.llm_temperature
        self._max_tokens = settings.llm_max_tokens
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=120.0)
        return self._client

    async def complete(
        self,
        prompt: str,
        system: str = "",
        temperature: float | None = None,
        max_tokens: int | None = None,
        model: str | None = None,
    ) -> str:
        """Send a completion request to the LLM API."""
        client = await self._get_client()

        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model or self._model,
            "messages": messages,
            "temperature": temperature if temperature is not None else self._temperature,
            "max_tokens": max_tokens or self._max_tokens,
        }

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        try:
            response = await client.post(
                f"{self._api_base}/chat/completions",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as e:
            logger.error("llm_api_error", status=e.response.status_code, body=e.response.text[:500])
            raise
        except Exception as e:
            logger.error("llm_request_failed", error=str(e))
            raise

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None


class BaseGenerator(abc.ABC):
    """Abstract base class for all generators."""

    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm or LLMClient()

    @abc.abstractmethod
    async def generate(
        self,
        prompt: str,
        context: list[str] | None = None,
        **kwargs: Any,
    ) -> str:
        """Generate a response for the given prompt."""
        ...
