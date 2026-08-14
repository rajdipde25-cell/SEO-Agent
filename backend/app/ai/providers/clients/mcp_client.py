"""MCP client wrapper exposing model-invoking tools as standard LLMProvider instances."""

from __future__ import annotations

import logging
import time
import httpx
from typing import Any

from app.ai.providers.base import LLMProvider, ChatMessage, ChatResult, ProviderHealth, ProviderError
from app.core.ssrf_guard import SAFE_EVENT_HOOKS
from app.ai.providers.capabilities import Capabilities

logger = logging.getLogger(__name__)

class MCPClientProvider(LLMProvider):
    """Wraps an MCP server's completion/chat tool as an LLMProvider."""

    def __init__(
        self,
        *,
        provider_config_id: str,
        capabilities: Capabilities,
        base_url: str,
        model: str,  # This will represent the tool name or the model identifier passed to the tool
        api_key: str | None = None,
        timeout: int = 60,
        extra_headers: dict | None = None,
        temperature: float | None = None,
        top_p: float | None = None,
        max_tokens: int | None = None,
    ) -> None:
        super().__init__(provider_config_id=provider_config_id, capabilities=capabilities)
        self.base_url = base_url.rstrip("/")
        self.tool_or_model = model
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

    async def _call_mcp_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Call a tool on the MCP server via JSON-RPC or direct HTTP."""
        headers = self._get_headers()
        
        # We try standard JSON-RPC 2.0 payload format first
        jsonrpc_payload = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            },
            "id": 1
        }
        
        # We also support a simplified direct tool call payload (e.g. for simple HTTP gateways)
        direct_payload = {
            "name": tool_name,
            "arguments": arguments
        }

        # Try JSON-RPC on base URL, fallback to direct POST or /call endpoints
        errors = []
        for endpoint, payload in [
            (self.base_url, jsonrpc_payload),
            (f"{self.base_url}/tools/call", direct_payload),
            (f"{self.base_url}/call", direct_payload),
        ]:
            try:
                async with httpx.AsyncClient(timeout=self.timeout, event_hooks=SAFE_EVENT_HOOKS) as client:
                    response = await client.post(endpoint, json=payload, headers=headers)
                    if response.status_code == 200:
                        res_data = response.json()
                        # If it's JSON-RPC, unpack it
                        if "result" in res_data:
                            return res_data["result"]
                        return res_data
                    else:
                        errors.append(f"Endpoint {endpoint} returned status {response.status_code}: {response.text}")
            except Exception as e:
                errors.append(f"Failed to connect to {endpoint}: {e}")
                
        raise ProviderError(f"MCP tool call failed on all endpoints. Errors: {'; '.join(errors)}", retryable=True)

    async def chat(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float | None = None,
        top_p: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatResult:
        # Determine the tool name. If model contains a slash, maybe format is tool_name/model_name
        tool_name = "chat"
        model_arg = self.tool_or_model
        
        if "/" in self.tool_or_model:
            tool_name, model_arg = self.tool_or_model.split("/", 1)
        elif self.tool_or_model:
            # If a specific tool name is configured, use it, otherwise fall back to common tool names
            tool_name = self.tool_or_model

        # Build prompt from messages
        prompt_parts = []
        for m in messages:
            prompt_parts.append(f"{m.role.capitalize()}: {m.content}")
        prompt_str = "\n".join(prompt_parts)

        # Standard arguments that should be compatible with most MCP chat/completions tools
        arguments = {
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "prompt": prompt_str,
            "model": model_arg,
            "temperature": temperature if temperature is not None else self.temperature,
            "max_tokens": max_tokens if max_tokens is not None else self.max_tokens,
        }

        result = await self._call_mcp_tool(tool_name, arguments)
        
        # Standard MCP tools return content list of text/image objects
        # e.g., {"content": [{"type": "text", "text": "..."}], "isError": false}
        content_items = result.get("content", [])
        text = ""
        for item in content_items:
            if item.get("type") == "text":
                text += item.get("text", "")

        if not text and "text" in result:
            text = str(result["text"])
        elif not text and "content" in result and isinstance(result["content"], str):
            text = result["content"]

        if not text:
            raise ProviderError(f"MCP server response contains no readable text content: {result}", retryable=False)

        # Usage reporting is optional in MCP but if returned, extract it
        usage = result.get("usage", {})
        tokens_in = usage.get("input_tokens") or usage.get("prompt_tokens")
        tokens_out = usage.get("output_tokens") or usage.get("completion_tokens")

        return ChatResult(
            text=text,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            raw=result,
            model=model_arg
        )

    async def list_models(self) -> list[str]:
        # Lists tools instead of models since this is an MCP server
        headers = self._get_headers()
        jsonrpc_payload = {
            "jsonrpc": "2.0",
            "method": "tools/list",
            "params": {},
            "id": 1
        }
        try:
            async with httpx.AsyncClient(timeout=10, event_hooks=SAFE_EVENT_HOOKS) as client:
                # Try standard list_tools first
                for endpoint, payload in [
                    (self.base_url, jsonrpc_payload),
                    (f"{self.base_url}/tools/list", {}),
                    (f"{self.base_url}/tools", {}),
                ]:
                    try:
                        response = await client.post(endpoint, json=payload, headers=headers)
                        if response.status_code == 200:
                            data = response.json()
                            result = data.get("result", data)
                            tools = result.get("tools", [])
                            return [t["name"] for t in tools]
                    except Exception:
                        continue
        except Exception:
            pass
        return [self.tool_or_model]

    async def health_check(self) -> ProviderHealth:
        start_time = time.perf_counter()
        try:
            # Try to list tools as health check
            tools = await self.list_models()
            latency = int((time.perf_counter() - start_time) * 1000)
            return ProviderHealth(ok=True, latency_ms=latency, checked_models=tools)
        except Exception as e:
            return ProviderHealth(ok=False, error=str(e))
