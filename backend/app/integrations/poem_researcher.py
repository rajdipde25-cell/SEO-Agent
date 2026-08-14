"""POEM Researcher — auto-populate EARNED media entries from official public APIs.

Sources (all optional, gracefully skipped when unconfigured):
  • Reddit  — OAuth2 client_credentials → /search.json
  • YouTube — Data API v3 → /youtube/v3/search
  • Web     — DuckDuckGo HTML scrape (primary, free, no key) → SearXNG →
              Exa → Tavily (final fallback, official API, needs a free key)

DuckDuckGo has no official general-search API; the HTML scrape is
unauthenticated and best-effort — DuckDuckGo may rate-limit or serve a
block/CAPTCHA page for automated traffic (this happens more often from
datacenter/cloud IPs than from residential ones). Any failure or empty/blocked
response falls through to the next source rather than being treated as
"brand has zero mentions", so Tavily is what guarantees results actually show
up once hosted.

The top 5 web search results are then re-scraped in parallel via the free
Jina Reader API (https://r.jina.ai/<url>), swapping the short search-engine
snippet for the full page Markdown so the LLM can audit the actual article
for backlink anchors, sentiment, and brand context.

Raw results are normalised by the LLM gateway into POEMEntryDraft objects;
if the LLM is unavailable, _compute_defaults() builds plain entries directly.

Public API:
    entries = await build_earned_entries(
        root_url="https://example.com",
        organization_id="<uuid-str>",
    )

Never raises: any uncaught exception returns [].
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import re
from urllib.parse import parse_qs, unquote, urlparse

import httpx
from bs4 import BeautifulSoup

from app.core.enums import POEMChannel, POEMSource
from app.engine.poem_builder import POEMEntryDraft

logger = logging.getLogger(__name__)

_USER_AGENT = "WebsiteIntelligencePlatformBot/1.0 (+https://example.com/bot)"
_HTTP_TIMEOUT = 10.0
# DuckDuckGo's HTML endpoint blocks the bot user-agent used elsewhere in this
# module far more aggressively; a plain browser UA blends in with normal
# traffic and is far less likely to be treated as automated.
_BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_brand(root_url: str) -> str:
    """Return the bare domain name, e.g. 'example.com' from any URL form."""
    parsed = urlparse(root_url if "://" in root_url else f"https://{root_url}")
    host = parsed.hostname or root_url
    # strip leading www.
    host = re.sub(r"^www\.", "", host)
    return host


def _settings_obj():
    from app.core.config import get_settings
    return get_settings()


# ---------------------------------------------------------------------------
# Reddit fetcher
# ---------------------------------------------------------------------------

async def _fetch_reddit(brand: str, settings=None) -> list[dict]:
    if settings is None:
        settings = _settings_obj()
    client_id = settings.reddit_client_id
    client_secret = settings.reddit_client_secret
    if not client_id or not client_secret:
        return []

    credentials = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    try:
        async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT) as client:
            # Obtain Bearer token
            token_resp = await client.post(
                "https://www.reddit.com/api/v1/access_token",
                data={"grant_type": "client_credentials"},
                headers={
                    "Authorization": f"Basic {credentials}",
                    "User-Agent": _USER_AGENT,
                },
            )
            token_resp.raise_for_status()
            token = token_resp.json().get("access_token", "")
            if not token:
                logger.warning("Reddit: empty access token")
                return []

            # Search for brand mentions
            search_resp = await client.get(
                "https://oauth.reddit.com/search.json",
                params={"q": brand, "sort": "relevance", "limit": 10},
                headers={
                    "Authorization": f"Bearer {token}",
                    "User-Agent": _USER_AGENT,
                },
            )
            search_resp.raise_for_status()
            children = (
                search_resp.json()
                .get("data", {})
                .get("children", [])
            )
            results = []
            for child in children:
                d = child.get("data", {})
                results.append({
                    "source": "reddit",
                    "title": d.get("title", ""),
                    "url": f"https://reddit.com{d.get('permalink', '')}",
                    "content": d.get("selftext", "") or d.get("title", ""),
                    "score": d.get("score", 0),
                    "subreddit": d.get("subreddit", ""),
                })
            return results
    except Exception as exc:
        logger.warning("Reddit fetch failed: %s", exc)
        return []


# ---------------------------------------------------------------------------
# YouTube fetcher
# ---------------------------------------------------------------------------

async def _fetch_youtube(brand: str, settings=None) -> list[dict]:
    if settings is None:
        settings = _settings_obj()
    api_key = settings.youtube_data_api_key
    if not api_key:
        return []

    try:
        async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT) as client:
            resp = await client.get(
                "https://www.googleapis.com/youtube/v3/search",
                params={
                    "part": "snippet",
                    "q": f"{brand} review",
                    "type": "video",
                    "maxResults": 10,
                    "key": api_key,
                },
                headers={"User-Agent": _USER_AGENT},
            )
            resp.raise_for_status()
            items = resp.json().get("items", [])
            results = []
            for item in items:
                snippet = item.get("snippet", {})
                video_id = item.get("id", {}).get("videoId", "")
                results.append({
                    "source": "youtube",
                    "title": snippet.get("title", ""),
                    "url": f"https://www.youtube.com/watch?v={video_id}" if video_id else "",
                    "content": snippet.get("description", ""),
                    "channelTitle": snippet.get("channelTitle", ""),
                    "publishedAt": snippet.get("publishedAt", ""),
                })
            return results
    except Exception as exc:
        logger.warning("YouTube fetch failed: %s", exc)
        return []


# ---------------------------------------------------------------------------
# Web search — DuckDuckGo → SearXNG → Exa → Tavily
# ---------------------------------------------------------------------------

def _unwrap_duckduckgo_redirect(href: str) -> str:
    """DuckDuckGo result links are '//duckduckgo.com/l/?uddg=<url-encoded-url>&rut=...'
    rather than the direct URL — unwrap to the real target so downstream Jina
    scraping/dedup works against the actual article, not a DDG redirect link.
    """
    if not href:
        return ""
    if "uddg=" in href:
        query = urlparse(href if "://" in href else f"https:{href}").query
        parsed = parse_qs(query).get("uddg")
        if parsed:
            return unquote(parsed[0])
    return href


async def _fetch_duckduckgo(brand: str, settings=None) -> list[dict] | None:
    """Best-effort scrape of DuckDuckGo's HTML results page — free, no API key.

    Unofficial and unauthenticated: DuckDuckGo may rate-limit or serve a
    block/CAPTCHA page for automated traffic, especially from datacenter IPs.
    Returns None (not []) on any failure/empty page so the caller falls
    through to the next source instead of treating "blocked" as "brand has
    zero mentions".
    """
    try:
        async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT, follow_redirects=True) as client:
            resp = await client.get(
                "https://html.duckduckgo.com/html/",
                params={"q": f"{brand} mention", "kl": "us-en"},
                headers={"User-Agent": _BROWSER_USER_AGENT},
            )
            if resp.status_code != 200:
                logger.warning("DuckDuckGo returned %s", resp.status_code)
                return None

            soup = BeautifulSoup(resp.text, "lxml")
            blocks = soup.select("div.result")
            if not blocks:
                return None

            results = []
            for block in blocks[:10]:
                title_el = block.select_one("a.result__a")
                if not title_el:
                    continue
                snippet_el = block.select_one("a.result__snippet")
                results.append({
                    "source": "duckduckgo",
                    "title": title_el.get_text(strip=True),
                    "url": _unwrap_duckduckgo_redirect(title_el.get("href", "")),
                    "content": snippet_el.get_text(strip=True) if snippet_el else "",
                })
            return results or None
    except Exception as exc:
        logger.warning("DuckDuckGo fetch failed: %s", exc)
        return None


async def _fetch_searxng(brand: str, settings=None) -> list[dict] | None:
    """Returns list on success, None to signal fallback needed."""
    if settings is None:
        settings = _settings_obj()
    base_url = settings.searxng_base_url
    if not base_url:
        return None

    try:
        async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT) as client:
            resp = await client.get(
                f"{base_url.rstrip('/')}/search",
                params={"q": f"{brand} mention", "format": "json"},
                headers={"User-Agent": _USER_AGENT},
            )
            resp.raise_for_status()
            raw_results = resp.json().get("results", [])
            return [
                {
                    "source": "searxng",
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("content", ""),
                }
                for r in raw_results[:10]
            ]
    except Exception as exc:
        logger.warning("SearXNG fetch failed: %s", exc)
        return None


async def _fetch_exa(brand: str, settings=None) -> list[dict] | None:
    """Returns list on success, None to signal fallback needed."""
    if settings is None:
        settings = _settings_obj()
    api_key = settings.exa_api_key
    if not api_key:
        return None

    try:
        async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT) as client:
            resp = await client.post(
                "https://api.exa.ai/search",
                json={"query": f"{brand} brand mention", "numResults": 10},
                headers={
                    "x-api-key": api_key,
                    "Content-Type": "application/json",
                    "User-Agent": _USER_AGENT,
                },
            )
            resp.raise_for_status()
            items = resp.json().get("results", [])
            return [
                {
                    "source": "exa",
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("text", "") or r.get("snippet", ""),
                }
                for r in items
            ]
    except Exception as exc:
        logger.warning("Exa fetch failed: %s", exc)
        return None


async def _fetch_tavily(brand: str, settings=None) -> list[dict]:
    if settings is None:
        settings = _settings_obj()
    api_key = settings.tavily_api_key
    if not api_key:
        return []

    try:
        async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT) as client:
            resp = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": api_key,
                    "query": f"{brand} review mention",
                    "max_results": 10,
                },
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": _USER_AGENT,
                },
            )
            resp.raise_for_status()
            items = resp.json().get("results", [])
            return [
                {
                    "source": "tavily",
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("content", ""),
                }
                for r in items
            ]
    except Exception as exc:
        logger.warning("Tavily fetch failed: %s", exc)
        return []


async def _fetch_web(brand: str, settings=None) -> list[dict]:
    """DuckDuckGo (free, no key) → SearXNG → Exa → Tavily fallback chain."""
    result = await _fetch_duckduckgo(brand, settings)
    if result is not None:
        return result

    result = await _fetch_searxng(brand, settings)
    if result is not None:
        return result

    result = await _fetch_exa(brand, settings)
    if result is not None:
        return result

    return await _fetch_tavily(brand, settings)


# ---------------------------------------------------------------------------
# Jina Reader — full-page scrape enrichment for web search results
# ---------------------------------------------------------------------------

_JINA_CONTENT_CHAR_LIMIT = 6000


async def _scrape_page_with_jina(url: str, client: httpx.AsyncClient) -> str | None:
    """Fetch clean Markdown content for a URL via the free Jina Reader API."""
    if not url:
        return None
    try:
        resp = await client.get(
            f"https://r.jina.ai/{url}",
            timeout=5.0,
            headers={"User-Agent": _USER_AGENT},
        )
        if resp.status_code == 200:
            return resp.text
        logger.warning("Jina Reader returned %s for %s", resp.status_code, url)
        return None
    except Exception as exc:
        logger.warning("Jina Reader fetch failed for %s: %s", url, exc)
        return None


async def _enrich_web_results_with_jina(web_results: list[dict]) -> list[dict]:
    """Replace the short search-engine snippet with the full page Markdown
    (via Jina Reader) for the top 5 web search results, so the LLM structuring
    step can audit the actual article for backlink anchors, sentiment, and
    brand context instead of a one-line snippet.
    """
    top = [r for r in web_results if r.get("url")][:5]
    if not top:
        return web_results

    async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT) as client:
        scraped = await asyncio.gather(
            *[_scrape_page_with_jina(r["url"], client) for r in top],
            return_exceptions=True,
        )

    scraped_by_url = {
        r["url"]: text[:_JINA_CONTENT_CHAR_LIMIT]
        for r, text in zip(top, scraped)
        if isinstance(text, str) and text
    }
    if not scraped_by_url:
        return web_results

    return [
        {**r, "content": scraped_by_url[r["url"]]} if r.get("url") in scraped_by_url else r
        for r in web_results
    ]


# ---------------------------------------------------------------------------
# LLM structuring layer
# ---------------------------------------------------------------------------

def _compute_defaults(raw: list[dict], brand: str) -> list[POEMEntryDraft]:
    """Fallback when LLM is unavailable: build one entry per raw result."""
    entries = []
    for item in raw[:20]:
        title = (item.get("title") or "").strip()
        if not title:
            continue
        entries.append(
            POEMEntryDraft(
                channel=POEMChannel.EARNED,
                source=POEMSource.AUTO,
                title=title[:200],
                description=(item.get("content") or "")[:500],
                metrics={
                    "url": item.get("url", ""),
                    "platform": item.get("source", "web"),
                },
            )
        )
    return entries


async def _structure_with_llm(
    raw: list[dict], brand: str, organization_id: str
) -> list[POEMEntryDraft]:
    """Normalise raw API results into POEMEntryDraft via the LLM gateway.

    Falls back to _compute_defaults() if LLM is unavailable or errors.
    """
    try:
        from app.ai.providers.base import ChatMessage
        from app.ai.providers.gateway import execute_chat
        from app.core.db import AsyncSessionLocal

        snippet = json.dumps(raw[:15], ensure_ascii=False)
        prompt = (
            f"You are normalising raw brand-mention search results for '{brand}' "
            f"into structured media entries. Given the following JSON list of results:\n\n"
            f"{snippet}\n\n"
            f"Return ONLY a JSON array (no markdown, no explanation) of up to 15 objects, "
            f'each with exactly these keys: "title" (string, max 200 chars), '
            f'"description" (string, max 500 chars, summarise the mention in plain English), '
            f'"platform" (string, e.g. "reddit", "youtube", "web"), '
            f'"url" (string). Omit results that are not genuine brand mentions.'
        )

        async with AsyncSessionLocal() as db:
            import uuid
            org_uuid = uuid.UUID(organization_id) if isinstance(organization_id, str) else organization_id
            response = await execute_chat(
                db=db,
                organization_id=org_uuid,
                messages=[ChatMessage(role="user", content=prompt)],
                task_type="poem_researcher",
            )

        if response is None:
            raise RuntimeError("execute_chat returned no result (no provider available)")

        # Parse LLM response
        text = response.text
        # Strip markdown fences if present
        text = re.sub(r"^```[a-z]*\n?", "", text.strip())
        text = re.sub(r"\n?```$", "", text.strip())
        items = json.loads(text)
        if not isinstance(items, list):
            raise ValueError("LLM returned non-list")

        entries = []
        for item in items:
            title = str(item.get("title", "")).strip()
            if not title:
                continue
            entries.append(
                POEMEntryDraft(
                    channel=POEMChannel.EARNED,
                    source=POEMSource.AUTO,
                    title=title[:200],
                    description=str(item.get("description", ""))[:500],
                    metrics={
                        "url": str(item.get("url", "")),
                        "platform": str(item.get("platform", "web")),
                    },
                )
            )
        return entries

    except Exception as exc:
        logger.warning("LLM structuring failed (%s), using defaults", exc)
        return _compute_defaults(raw, brand)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def build_earned_entries(
    *,
    root_url: str,
    organization_id: str,
    settings=None,
) -> list[POEMEntryDraft]:
    """Fetch brand mentions from all configured sources and return EARNED entries.

    Never raises — any uncaught exception returns an empty list so the owning
    scan is never blocked.
    """
    try:
        brand = _extract_brand(root_url)

        reddit_raw, yt_raw, web_raw = await asyncio.gather(
            _fetch_reddit(brand, settings),
            _fetch_youtube(brand, settings),
            _fetch_web(brand, settings),
            return_exceptions=True,
        )

        if isinstance(web_raw, list) and web_raw:
            web_raw = await _enrich_web_results_with_jina(web_raw)

        all_raw: list[dict] = []
        for result in (reddit_raw, yt_raw, web_raw):
            if isinstance(result, list):
                all_raw.extend(result)

        if not all_raw:
            return []

        return await _structure_with_llm(all_raw, brand, organization_id)

    except Exception:
        logger.exception("POEM earned researcher failed for %s — returning []", root_url)
        return []
