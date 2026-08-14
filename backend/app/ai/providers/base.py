"""LLMProvider — the interface every AI backend (official API, OpenAI-/
Anthropic-compatible gateway, MCP server, or fully custom endpoint) implements.

The rest of the platform (agents, patch generator, prompt renderer) only ever
talks to this interface via the gateway/router — never to a concrete client
class directly, so adding a new kind of endpoint never requires touching
calling code.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import AsyncIterator

from app.ai.providers.capabilities import Capabilities


@dataclass
class ChatMessage:
    role: str  # "system" | "user" | "assistant"
    content: str


@dataclass
class ChatResult:
    text: str
    tokens_in: int | None = None
    tokens_out: int | None = None
    raw: dict | None = None
    model: str | None = None


@dataclass
class ProviderHealth:
    ok: bool
    latency_ms: int | None = None
    error: str | None = None
    checked_models: list[str] = field(default_factory=list)


class ProviderError(Exception):
    """Raised for any provider-side failure (timeout, rate limit, 5xx, bad
    response shape). The gateway catches this specifically to trigger fallback.
    """

    def __init__(self, message: str, *, retryable: bool = True) -> None:
        super().__init__(message)
        self.retryable = retryable


class LLMProvider(abc.ABC):
    """Implemented by each concrete client in app.ai.providers.clients.*"""

    def __init__(self, *, provider_config_id: str, capabilities: Capabilities) -> None:
        self.provider_config_id = provider_config_id
        self.capabilities = capabilities

    @abc.abstractmethod
    async def chat(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float | None = None,
        top_p: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatResult:
        """Single-shot completion. Raise ProviderError on failure."""
        raise NotImplementedError

    async def stream(
        self, messages: list[ChatMessage], **kwargs
    ) -> AsyncIterator[str]:
        """Optional. Default falls back to non-streaming chat() and yields once."""
        result = await self.chat(messages, **kwargs)
        yield result.text

    @abc.abstractmethod
    async def list_models(self) -> list[str]:
        """Best-effort model discovery for the Settings UI. Return [] if the
        endpoint has no discovery mechanism (e.g. some custom gateways).
        """
        raise NotImplementedError

    @abc.abstractmethod
    async def health_check(self) -> ProviderHealth:
        """Cheap connectivity check used both at save-time validation and by
        periodic monitoring / the circuit breaker.
        """
        raise NotImplementedError
