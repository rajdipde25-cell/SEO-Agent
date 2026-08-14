"""Process-lifetime shared httpx.AsyncClient for outbound integration calls.

Integrations (PageSpeed Insights, CrUX, GitHub, GitLab, ...) used to open a
fresh `httpx.AsyncClient` per call, paying a new TCP+TLS handshake every time
even when calling the same host repeatedly within a scan. A single shared
client keeps connections alive (keep-alive/pooling) across calls; per-call
timeouts are still honored via httpx's per-request timeout override.
"""

from __future__ import annotations

import httpx

from app.core.ssrf_guard import SAFE_EVENT_HOOKS

_client: httpx.AsyncClient | None = None


def get_http_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(http2=True, event_hooks=SAFE_EVENT_HOOKS)
    return _client


async def aclose_http_client() -> None:
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
    _client = None
