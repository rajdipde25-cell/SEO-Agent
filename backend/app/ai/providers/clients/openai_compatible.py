"""OpenAI-compatible LLM Provider Client."""

from __future__ import annotations

import logging
import time
from typing import AsyncIterator
import httpx

from app.ai.providers.base import LLMProvider, ChatMessage, ChatResult, ProviderHealth, ProviderError
from app.core.ssrf_guard import SAFE_EVENT_HOOKS
from app.ai.providers.capabilities import Capabilities

logger = logging.getLogger(__name__)

class OpenAICompatibleProvider(LLMProvider):
    """Client for any OpenAI-compatible API endpoint."""

    def __init__(
        self,
        *,
        provider_config_id: str,
        capabilities: Capabilities,
        base_url: str,
        model: str,
        api_key: str | None = None,
        timeout: int = 60,
        extra_headers: dict | None = None,
        temperature: float | None = None,
        top_p: float | None = None,
        max_tokens: int | None = None,
    ) -> None:
        super().__init__(provider_config_id=provider_config_id, capabilities=capabilities)
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout = timeout
        self.extra_headers = extra_headers or {}
        self.temperature = temperature
        self.top_p = top_p
        self.max_tokens = max_tokens

    def _get_headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            **self.extra_headers
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def chat(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float | None = None,
        top_p: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatResult:
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
        }
        
        # Override defaults with call-specific settings if provided
        temp = temperature if temperature is not None else self.temperature
        if temp is not None:
            payload["temperature"] = temp
            
        tp = top_p if top_p is not None else self.top_p
        if tp is not None:
            payload["top_p"] = tp
            
        mt = max_tokens if max_tokens is not None else self.max_tokens
        if mt is not None:
            payload["max_tokens"] = mt

        headers = self._get_headers()

        try:
            async with httpx.AsyncClient(timeout=self.timeout, event_hooks=SAFE_EVENT_HOOKS) as client:
                response = await client.post(url, json=payload, headers=headers)

                if response.status_code != 200:
                    retryable = response.status_code in [429, 502, 503, 504]
                    raise ProviderError(
                        f"OpenAI-compat API error ({response.status_code}): {response.text}",
                        retryable=retryable
                    )
                
                data = response.json()
                choice = data["choices"][0]
                text = choice["message"]["content"]
                
                usage = data.get("usage", {})
                tokens_in = usage.get("prompt_tokens")
                tokens_out = usage.get("completion_tokens")
                
                return ChatResult(
                    text=text,
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    raw=data,
                    model=data.get("model", self.model)
                )
        except httpx.HTTPError as e:
            raise ProviderError(f"HTTP connection error: {e}", retryable=True)
        except (KeyError, IndexError) as e:
            raise ProviderError(f"Malformed API response: {e}", retryable=False)

    async def stream(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float | None = None,
        top_p: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        # If streaming capability is disabled or unsupported, fall back to chat
        if not self.capabilities.streaming:
            async for chunk in super().stream(messages, temperature=temperature, top_p=top_p, max_tokens=max_tokens):
                yield chunk
            return

        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": True
        }
        
        temp = temperature if temperature is not None else self.temperature
        if temp is not None:
            payload["temperature"] = temp
        tp = top_p if top_p is not None else self.top_p
        if tp is not None:
            payload["top_p"] = tp
        mt = max_tokens if max_tokens is not None else self.max_tokens
        if mt is not None:
            payload["max_tokens"] = mt

        headers = self._get_headers()

        try:
            async with httpx.AsyncClient(timeout=self.timeout, event_hooks=SAFE_EVENT_HOOKS) as client:
                async with client.stream("POST", url, json=payload, headers=headers) as response:
                    if response.status_code != 200:
                        body = await response.aread()
                        raise ProviderError(f"Streaming error ({response.status_code}): {body.decode()}", retryable=True)
                    
                    async for line in response.aiter_lines():
                        line = line.strip()
                        if not line:
                            continue
                        if line.startswith("data: "):
                            data_str = line[6:]
                            if data_str == "[DONE]":
                                break
                            
                            try:
                                import json
                                chunk_data = json.loads(data_str)
                                choices = chunk_data.get("choices", [])
                                if choices:
                                    delta = choices[0].get("delta", {})
                                    content = delta.get("content", "")
                                    if content:
                                        yield content
                            except (json.JSONDecodeError, KeyError, IndexError):
                                continue
        except httpx.HTTPError as e:
            raise ProviderError(f"HTTP streaming error: {e}", retryable=True)

    async def list_models(self) -> list[str]:
        url = f"{self.base_url}/models"
        headers = self._get_headers()
        try:
            async with httpx.AsyncClient(timeout=10, event_hooks=SAFE_EVENT_HOOKS) as client:
                response = await client.get(url, headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    models = [m["id"] for m in data.get("data", [])]
                    return models
                return []
        except Exception:
            return []

    async def health_check(self) -> ProviderHealth:
        # Perform a cheap test call with max_tokens=1
        start_time = time.perf_counter()
        try:
            messages = [ChatMessage(role="user", content="ping")]
            await self.chat(messages, max_tokens=1)
            latency = int((time.perf_counter() - start_time) * 1000)
            discovered = await self.list_models()
            return ProviderHealth(ok=True, latency_ms=latency, checked_models=discovered)
        except Exception as e:
            return ProviderHealth(ok=False, error=str(e))
