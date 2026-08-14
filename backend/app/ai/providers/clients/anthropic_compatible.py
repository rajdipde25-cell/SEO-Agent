"""Anthropic-compatible LLM Provider Client."""

from __future__ import annotations

import logging
import time
from typing import AsyncIterator
import httpx

from app.ai.providers.base import LLMProvider, ChatMessage, ChatResult, ProviderHealth, ProviderError
from app.core.ssrf_guard import SAFE_EVENT_HOOKS
from app.ai.providers.capabilities import Capabilities

logger = logging.getLogger(__name__)

class AnthropicCompatibleProvider(LLMProvider):
    """Client for any Anthropic-compatible API endpoint."""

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
            "anthropic-version": "2023-06-01",
            **self.extra_headers
        }
        if self.api_key:
            headers["x-api-key"] = self.api_key
        return headers

    async def chat(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float | None = None,
        top_p: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatResult:
        url = f"{self.base_url}/messages"
        
        # Anthropic requires system prompt as a separate top-level parameter
        system_content = ""
        filtered_messages = []
        for m in messages:
            if m.role == "system":
                system_content += m.content + "\n"
            else:
                filtered_messages.append({"role": m.role, "content": m.content})
                
        payload = {
            "model": self.model,
            "messages": filtered_messages,
            "max_tokens": max_tokens if max_tokens is not None else (self.max_tokens or 1024),
        }
        
        if system_content:
            payload["system"] = system_content.strip()

        temp = temperature if temperature is not None else self.temperature
        if temp is not None:
            payload["temperature"] = temp
            
        tp = top_p if top_p is not None else self.top_p
        if tp is not None:
            payload["top_p"] = tp

        headers = self._get_headers()

        try:
            async with httpx.AsyncClient(timeout=self.timeout, event_hooks=SAFE_EVENT_HOOKS) as client:
                response = await client.post(url, json=payload, headers=headers)

                if response.status_code != 200:
                    retryable = response.status_code in [429, 502, 503, 504]
                    raise ProviderError(
                        f"Anthropic API error ({response.status_code}): {response.text}",
                        retryable=retryable
                    )
                
                data = response.json()
                
                # Extract text content
                text_blocks = [block["text"] for block in data.get("content", []) if block.get("type") == "text"]
                text = "".join(text_blocks)
                
                usage = data.get("usage", {})
                tokens_in = usage.get("input_tokens")
                tokens_out = usage.get("output_tokens")
                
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
        if not self.capabilities.streaming:
            async for chunk in super().stream(messages, temperature=temperature, top_p=top_p, max_tokens=max_tokens):
                yield chunk
            return

        url = f"{self.base_url}/messages"
        
        system_content = ""
        filtered_messages = []
        for m in messages:
            if m.role == "system":
                system_content += m.content + "\n"
            else:
                filtered_messages.append({"role": m.role, "content": m.content})
                
        payload = {
            "model": self.model,
            "messages": filtered_messages,
            "max_tokens": max_tokens if max_tokens is not None else (self.max_tokens or 1024),
            "stream": True
        }
        
        if system_content:
            payload["system"] = system_content.strip()
        temp = temperature if temperature is not None else self.temperature
        if temp is not None:
            payload["temperature"] = temp
        tp = top_p if top_p is not None else self.top_p
        if tp is not None:
            payload["top_p"] = tp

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
                            try:
                                import json
                                event = json.loads(data_str)
                                event_type = event.get("type")
                                
                                if event_type == "content_block_delta":
                                    delta = event.get("delta", {})
                                    if delta.get("type") == "text_delta":
                                        yield delta.get("text", "")
                            except (json.JSONDecodeError, KeyError):
                                continue
        except httpx.HTTPError as e:
            raise ProviderError(f"HTTP streaming error: {e}", retryable=True)

    async def list_models(self) -> list[str]:
        # Anthropic doesn't have a standardized, publicly stable models list API 
        # that is universally supported on compat gateways, so we return well-known ones.
        return [
            "claude-3-5-sonnet-20241022",
            "claude-3-5-haiku-20241022",
            "claude-3-opus-20240229",
            self.model
        ]

    async def health_check(self) -> ProviderHealth:
        start_time = time.perf_counter()
        try:
            messages = [ChatMessage(role="user", content="ping")]
            await self.chat(messages, max_tokens=1)
            latency = int((time.perf_counter() - start_time) * 1000)
            return ProviderHealth(ok=True, latency_ms=latency, checked_models=[self.model])
        except Exception as e:
            return ProviderHealth(ok=False, error=str(e))
