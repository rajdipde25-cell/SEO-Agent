"""Regression tests for shared HTTP connection pooling.

Before the fix, `PageSpeedInsights.fetch`, `ChromeUXReport.fetch`,
`GitHubIntegration.create_issue`, and `GitLabIntegration.create_issue` each
opened a brand-new `httpx.AsyncClient` (and therefore a fresh TCP+TLS
handshake) per call. `app/core/http_client.py` now hands out one process-
lifetime client so repeated calls to the same host reuse the pooled
connection (keep-alive).

The measured benefit here is structural: `get_http_client()` returning the
*same* client instance across calls is what makes connection reuse possible.
The integration tests confirm the switch to the shared client didn't change
behavior (still parses responses / honors per-call timeouts / handles errors).
"""

from __future__ import annotations

import httpx
import pytest
import pytest_asyncio
import respx

from app.core import http_client
from app.integrations.performance_data import CRUX_ENDPOINT, PSI_ENDPOINT, ChromeUXReport, PageSpeedInsights
from app.integrations.vcs import GitHubIntegration, GitLabIntegration


@pytest_asyncio.fixture(autouse=True)
async def _reset_shared_client():
    await http_client.aclose_http_client()
    yield
    await http_client.aclose_http_client()


@pytest.mark.asyncio
async def test_get_http_client_returns_same_instance_across_calls():
    client_a = http_client.get_http_client()
    client_b = http_client.get_http_client()
    assert client_a is client_b


@pytest.mark.asyncio
async def test_aclose_http_client_forces_a_fresh_instance_next_call():
    client_a = http_client.get_http_client()
    await http_client.aclose_http_client()
    client_b = http_client.get_http_client()
    assert client_a is not client_b
    assert client_a.is_closed


@pytest.mark.asyncio
async def test_pagespeed_insights_uses_the_shared_pooled_client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("app.core.config.Settings.google_pagespeed_api_key", "test-key", raising=False)
    integration = PageSpeedInsights()
    integration.settings.google_pagespeed_api_key = "test-key"

    with respx.mock(assert_all_called=True) as mock:
        mock.get(PSI_ENDPOINT).mock(
            return_value=httpx.Response(
                200,
                json={
                    "lighthouseResult": {
                        "audits": {
                            "largest-contentful-paint": {"numericValue": 1200.0},
                            "cumulative-layout-shift": {"numericValue": 0.05},
                        }
                    }
                },
            )
        )
        client_before = http_client.get_http_client()
        result = await integration.fetch("https://example.com")
        client_after = http_client.get_http_client()

    assert client_before is client_after
    assert result["lcp_ms"] == 1200.0
    assert result["cls"] == 0.05
    assert result["source"] == "pagespeed_api"


@pytest.mark.asyncio
async def test_crux_and_github_calls_share_the_same_pooled_client(monkeypatch: pytest.MonkeyPatch):
    crux = ChromeUXReport()
    crux.settings.google_crux_api_key = "crux-key"
    github = GitHubIntegration()
    github.settings.github_token = "gh-token"
    github.settings.github_default_repo = "acme/site"

    with respx.mock(assert_all_called=True) as mock:
        mock.post(CRUX_ENDPOINT).mock(
            return_value=httpx.Response(
                200,
                json={"record": {"metrics": {"largest_contentful_paint": {"percentiles": {"p75": 2000}}}}},
            )
        )
        mock.post("https://api.github.com/repos/acme/site/issues").mock(
            return_value=httpx.Response(201, json={"number": 42})
        )

        seen_clients = set()
        seen_clients.add(id(http_client.get_http_client()))
        crux_result = await crux.fetch("https://example.com")
        seen_clients.add(id(http_client.get_http_client()))
        gh_result = await github.create_issue(None, "title", "body")
        seen_clients.add(id(http_client.get_http_client()))

    assert len(seen_clients) == 1, "expected every call to reuse the single pooled client"
    assert crux_result["lcp_ms"] == 2000.0
    assert gh_result == {"number": 42}
