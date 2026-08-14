"""Unit tests for app.integrations.poem_researcher.

All tests are fully offline: no real HTTP calls, no database.
httpx.AsyncClient is patched via pytest-mock / unittest.mock.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_settings(**kwargs):
    """Return a simple namespace object standing in for Settings."""
    defaults = dict(
        reddit_client_id=None,
        reddit_client_secret=None,
        youtube_data_api_key=None,
        searxng_base_url=None,
        exa_api_key=None,
        tavily_api_key=None,
    )
    defaults.update(kwargs)
    return MagicMock(**defaults)


# ---------------------------------------------------------------------------
# _extract_brand
# ---------------------------------------------------------------------------

def test_extract_brand():
    from app.integrations.poem_researcher import _extract_brand

    assert _extract_brand("https://www.example.com/path?q=1") == "example.com"
    assert _extract_brand("http://example.com") == "example.com"
    assert _extract_brand("example.com") == "example.com"
    assert _extract_brand("https://sub.domain.io/foo") == "sub.domain.io"


# ---------------------------------------------------------------------------
# _fetch_reddit
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_fetch_reddit_skips_when_unconfigured():
    from app.integrations.poem_researcher import _fetch_reddit

    result = await _fetch_reddit("acme", _make_settings())
    assert result == []


@pytest.mark.asyncio
async def test_fetch_reddit_returns_results():
    from app.integrations.poem_researcher import _fetch_reddit

    token_payload = {"access_token": "tok123"}
    search_payload = {
        "data": {
            "children": [
                {
                    "data": {
                        "title": "Acme is great",
                        "permalink": "/r/test/comments/abc",
                        "selftext": "Really useful",
                        "score": 42,
                        "subreddit": "test",
                    }
                }
            ]
        }
    }

    mock_resp_token = MagicMock()
    mock_resp_token.raise_for_status = MagicMock()
    mock_resp_token.json = MagicMock(return_value=token_payload)

    mock_resp_search = MagicMock()
    mock_resp_search.raise_for_status = MagicMock()
    mock_resp_search.json = MagicMock(return_value=search_payload)

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.post = AsyncMock(return_value=mock_resp_token)
    mock_client.get = AsyncMock(return_value=mock_resp_search)

    settings = _make_settings(reddit_client_id="id", reddit_client_secret="secret")

    with patch("app.integrations.poem_researcher.httpx.AsyncClient", return_value=mock_client):
        result = await _fetch_reddit("acme", settings)

    assert len(result) == 1
    assert result[0]["title"] == "Acme is great"
    assert result[0]["source"] == "reddit"


# ---------------------------------------------------------------------------
# _fetch_youtube
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_fetch_youtube_skips_when_unconfigured():
    from app.integrations.poem_researcher import _fetch_youtube

    result = await _fetch_youtube("acme", _make_settings())
    assert result == []


@pytest.mark.asyncio
async def test_fetch_youtube_returns_results():
    from app.integrations.poem_researcher import _fetch_youtube

    yt_payload = {
        "items": [
            {
                "id": {"videoId": "abc123"},
                "snippet": {
                    "title": "Acme Review",
                    "description": "A great product",
                    "channelTitle": "TechChannel",
                    "publishedAt": "2025-01-01T00:00:00Z",
                },
            }
        ]
    }

    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json = MagicMock(return_value=yt_payload)

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=mock_resp)

    settings = _make_settings(youtube_data_api_key="yt-key")

    with patch("app.integrations.poem_researcher.httpx.AsyncClient", return_value=mock_client):
        result = await _fetch_youtube("acme", settings)

    assert len(result) == 1
    assert result[0]["title"] == "Acme Review"
    assert "abc123" in result[0]["url"]
    assert result[0]["source"] == "youtube"


# ---------------------------------------------------------------------------
# _fetch_web — SearXNG / Exa / Tavily
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_fetch_web_searxng_primary():
    from app.integrations.poem_researcher import _fetch_web

    searxng_payload = {
        "results": [
            {"title": "Acme mention", "url": "https://blog.example.com/acme", "content": "Acme does X"}
        ]
    }

    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json = MagicMock(return_value=searxng_payload)

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=mock_resp)

    settings = _make_settings(searxng_base_url="http://localhost:8080")

    with patch("app.integrations.poem_researcher.httpx.AsyncClient", return_value=mock_client):
        result = await _fetch_web("acme", settings)

    assert len(result) == 1
    assert result[0]["source"] == "searxng"


@pytest.mark.asyncio
async def test_fetch_web_falls_back_to_exa():
    from app.integrations.poem_researcher import _fetch_web

    exa_payload = {"results": [{"title": "Acme via Exa", "url": "https://example.com", "text": "exa content"}]}

    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json = MagicMock(return_value=exa_payload)

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.post = AsyncMock(return_value=mock_resp)

    # SearXNG unavailable (no base URL), Exa key set
    settings = _make_settings(exa_api_key="exa-key")

    with patch("app.integrations.poem_researcher.httpx.AsyncClient", return_value=mock_client):
        result = await _fetch_web("acme", settings)

    assert len(result) == 1
    assert result[0]["source"] == "exa"


@pytest.mark.asyncio
async def test_fetch_web_falls_back_to_tavily():
    from app.integrations.poem_researcher import _fetch_web

    tavily_payload = {"results": [{"title": "Acme via Tavily", "url": "https://example.com", "content": "tavily content"}]}

    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json = MagicMock(return_value=tavily_payload)

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.post = AsyncMock(return_value=mock_resp)

    # Neither SearXNG nor Exa configured, Tavily key set
    settings = _make_settings(tavily_api_key="tvly-key")

    with patch("app.integrations.poem_researcher.httpx.AsyncClient", return_value=mock_client):
        result = await _fetch_web("acme", settings)

    assert len(result) == 1
    assert result[0]["source"] == "tavily"


@pytest.mark.asyncio
async def test_fetch_web_all_unavailable():
    from app.integrations.poem_researcher import _fetch_web

    with patch("app.integrations.poem_researcher._fetch_duckduckgo", return_value=None):
        result = await _fetch_web("acme", _make_settings())
    assert result == []



# ---------------------------------------------------------------------------
# _structure_with_llm / _compute_defaults
# ---------------------------------------------------------------------------

def test_compute_defaults_basic():
    from app.integrations.poem_researcher import _compute_defaults
    from app.core.enums import POEMChannel, POEMSource

    raw = [
        {"title": "Acme reviewed", "content": "Great product", "url": "https://x.com", "source": "web"},
        {"title": "", "content": "no title item", "url": "", "source": "web"},
    ]
    entries = _compute_defaults(raw, "acme")
    assert len(entries) == 1
    assert entries[0].title == "Acme reviewed"
    assert entries[0].channel == POEMChannel.EARNED
    assert entries[0].source == POEMSource.AUTO


@pytest.mark.asyncio
async def test_structure_with_llm_falls_back_on_error():
    from app.integrations.poem_researcher import _structure_with_llm

    raw = [{"title": "Acme mention", "content": "seen online", "url": "https://x.com", "source": "web"}]

    # Make the DB session context manager raise to simulate LLM unavailability
    with patch(
        "app.core.db.AsyncSessionLocal",
        side_effect=Exception("DB unavailable"),
    ):
        entries = await _structure_with_llm(raw, "acme", "org-id-123")

    # Should fall back to _compute_defaults and return 1 entry
    assert len(entries) == 1
    assert entries[0].title == "Acme mention"


# ---------------------------------------------------------------------------
# build_earned_entries (integration-style, mocked fetchers)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_build_earned_entries_returns_empty_on_exception():
    from app.integrations.poem_researcher import build_earned_entries

    with patch(
        "app.integrations.poem_researcher._extract_brand",
        side_effect=RuntimeError("unexpected crash"),
    ):
        result = await build_earned_entries(root_url="https://example.com", organization_id="org-1")

    assert result == []


@pytest.mark.asyncio
async def test_build_earned_entries_aggregates_sources():
    from app.integrations.poem_researcher import build_earned_entries, POEMEntryDraft
    from app.core.enums import POEMChannel, POEMSource

    reddit_items = [{"title": "Reddit mention", "url": "https://reddit.com/r/t/1", "content": "r", "source": "reddit"}]
    yt_items = [{"title": "YouTube review", "url": "https://youtube.com/watch?v=1", "content": "y", "source": "youtube"}]
    web_items = [{"title": "Blog mention", "url": "https://blog.example.com", "content": "b", "source": "web"}]

    with (
        patch("app.integrations.poem_researcher._fetch_reddit", new=AsyncMock(return_value=reddit_items)),
        patch("app.integrations.poem_researcher._fetch_youtube", new=AsyncMock(return_value=yt_items)),
        patch("app.integrations.poem_researcher._fetch_web", new=AsyncMock(return_value=web_items)),
        patch(
            "app.integrations.poem_researcher._structure_with_llm",
            new=AsyncMock(
                return_value=[
                    POEMEntryDraft(
                        channel=POEMChannel.EARNED,
                        source=POEMSource.AUTO,
                        title="Combined mention",
                        description="desc",
                        metrics={"url": "", "platform": "web"},
                    )
                ]
            ),
        ),
    ):
        result = await build_earned_entries(
            root_url="https://example.com",
            organization_id="org-123",
        )

    assert len(result) == 1
    assert result[0].channel == POEMChannel.EARNED
    assert result[0].source == POEMSource.AUTO
