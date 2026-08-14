"""Custom LLM Provider Client with configurable request templates and response JSONPaths."""

from __future__ import annotations

import logging
import time
from typing import Any
import httpx

from app.ai.providers.base import LLMProvider, ChatMessage, ChatResult, ProviderHealth, ProviderError
from app.core.ssrf_guard import SAFE_EVENT_HOOKS
from app.ai.providers.capabilities import Capabilities

logger = logging.getLogger(__name__)

class CustomProvider(LLMProvider):
    """Client for fully custom endpoints, using templates and paths."""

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
        custom_request_template: dict | None = None,
        custom_response_text_path: str | None = None,
        custom_response_usage_path: str | None = None,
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
        
        # Default request template is OpenAI compatible if none provided
        self.custom_request_template = custom_request_template or {
            "model": "{model}",
            "messages": "{messages}",
            "temperature": "{temperature}",
            "max_tokens": "{max_tokens}"
        }
        self.custom_response_text_path = custom_response_text_path or "choices.0.message.content"
        self.custom_response_usage_path = custom_response_usage_path or "usage"

    def _get_headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            **self.extra_headers
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _render_template(self, template: Any, context: dict[str, Any]) -> Any:
        if isinstance(template, str):
            if template == "{messages}":
                return context["messages"]
            val = template
            for k, v in context.items():
                if f"{{{k}}}" in val:
                    val = val.replace(f"{{{k}}}", str(v) if v is not None else "")
            return val
        elif isinstance(template, dict):
            return {k: self._render_template(v, context) for k, v in template.items()}
        elif isinstance(template, list):
            return [self._render_template(item, context) for item in template]
        return template

    def _extract_by_path(self, data: Any, path: str | None) -> Any:
        if not path:
            return None
        parts = path.split(".")
        curr = data
        for part in parts:
            if isinstance(curr, dict):
                curr = curr.get(part)
            elif isinstance(curr, list):
                try:
                    curr = curr[int(part)]
                except (ValueError, IndexError):
                    return None
            else:
                return None
        return curr

    async def chat(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float | None = None,
        top_p: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatResult:
        # Construct single string prompt in case the template requires a string representation
        prompt_parts = []
        for m in messages:
            role_label = m.role.capitalize()
            prompt_parts.append(f"{role_label}: {m.content}")
        single_prompt = "\n".join(prompt_parts)

        context = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "prompt": single_prompt,
            "temperature": temperature if temperature is not None else self.temperature,
            "top_p": top_p if top_p is not None else self.top_p,
            "max_tokens": max_tokens if max_tokens is not None else self.max_tokens,
        }

        payload = self._render_template(self.custom_request_template, context)
        headers = self._get_headers()

        try:
            async with httpx.AsyncClient(timeout=self.timeout, event_hooks=SAFE_EVENT_HOOKS) as client:
                response = await client.post(self.base_url, json=payload, headers=headers)
                
                if response.status_code != 200:
                    retryable = response.status_code in [429, 502, 503, 504]
                    raise ProviderError(
                        f"Custom API error ({response.status_code}): {response.text}",
                        retryable=retryable
                    )
                
                data = response.json()
                
                # Extract text
                text = self._extract_by_path(data, self.custom_response_text_path)
                if text is None:
                    raise ProviderError(
                        f"Failed to extract text at path '{self.custom_response_text_path}' from response: {data}",
                        retryable=False
                    )
                
                # Extract usage if present
                tokens_in = None
                tokens_out = None
                usage = self._extract_by_path(data, self.custom_response_usage_path)
                if isinstance(usage, dict):
                    tokens_in = usage.get("prompt_tokens") or usage.get("input_tokens")
                    tokens_out = usage.get("completion_tokens") or usage.get("output_tokens")
                
                return ChatResult(
                    text=str(text),
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    raw=data,
                    model=self.model
                )
        except httpx.HTTPError as e:
            raise ProviderError(f"HTTP connection error: {e}", retryable=True)
        except Exception as e:
            if isinstance(e, ProviderError):
                raise e
            raise ProviderError(f"Error handling custom response: {e}", retryable=False)

    async def list_models(self) -> list[str]:
        return [self.model]

    async def health_check(self) -> ProviderHealth:
        start_time = time.perf_counter()
        try:
            messages = [ChatMessage(role="user", content="ping")]
            await self.chat(messages, max_tokens=1)
            latency = int((time.perf_counter() - start_time) * 1000)
            return ProviderHealth(ok=True, latency_ms=latency, checked_models=[self.model])
        except Exception as e:
            return ProviderHealth(ok=False, error=str(e))
