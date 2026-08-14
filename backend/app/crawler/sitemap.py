"""XML sitemap fetching and parsing, including recursive sitemap indexes.

Deliberately tolerant: any network error, timeout, or malformed XML results
in an empty list rather than an exception. Sitemaps are a "nice to have"
seed for discovery, not a hard requirement for the crawl to proceed.
"""

from __future__ import annotations

import logging

import httpx
from lxml import etree

from app.core.ssrf_guard import SAFE_EVENT_HOOKS

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 15.0
MAX_SITEMAP_RECURSION = 5
MAX_SITEMAPS_PER_INDEX = 100

_NAMESPACES = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


async def fetch_sitemap_urls(
    sitemap_url: str,
    *,
    user_agent: str,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    client: httpx.AsyncClient | None = None,
) -> list[str]:
    """Fetch `sitemap_url` and return every page URL it (transitively) lists.

    Handles both a plain <urlset> sitemap and a <sitemapindex> that points at
    further sitemaps, recursing up to `MAX_SITEMAP_RECURSION` levels deep.
    Never raises — returns [] on any failure.
    """
    owns_client = client is None
    http_client = client or httpx.AsyncClient(
        timeout=timeout,
        headers={"User-Agent": user_agent},
        follow_redirects=True,
        event_hooks=SAFE_EVENT_HOOKS,
    )
    try:
        return await _fetch_recursive(
            sitemap_url, http_client, depth=0, seen=set()
        )
    finally:
        if owns_client:
            await http_client.aclose()


async def _fetch_recursive(
    sitemap_url: str,
    client: httpx.AsyncClient,
    *,
    depth: int,
    seen: set[str],
) -> list[str]:
    if depth > MAX_SITEMAP_RECURSION or sitemap_url in seen:
        return []
    seen.add(sitemap_url)

    body = await _fetch_bytes(sitemap_url, client)
    if body is None:
        return []

    root = _parse_xml(body)
    if root is None:
        return []

    tag = etree.QName(root.tag).localname.lower() if root.tag is not None else ""

    if tag == "sitemapindex":
        child_sitemaps = [
            loc.text.strip()
            for loc in root.findall(".//sm:sitemap/sm:loc", namespaces=_NAMESPACES)
            if loc.text and loc.text.strip()
        ][:MAX_SITEMAPS_PER_INDEX]

        urls: list[str] = []
        for child_url in child_sitemaps:
            urls.extend(
                await _fetch_recursive(child_url, client, depth=depth + 1, seen=seen)
            )
        return urls

    if tag == "urlset":
        return [
            loc.text.strip()
            for loc in root.findall(".//sm:url/sm:loc", namespaces=_NAMESPACES)
            if loc.text and loc.text.strip()
        ]

    # Unknown root element (e.g. plain text sitemap wrongly served as XML,
    # or an HTML error page) — try namespace-agnostic fallback before giving up.
    fallback = [
        loc.text.strip()
        for loc in root.findall(".//{*}loc")
        if loc.text and loc.text.strip()
    ]
    return fallback


async def _fetch_bytes(url: str, client: httpx.AsyncClient) -> bytes | None:
    try:
        response = await client.get(url)
    except httpx.HTTPError as exc:
        logger.info("Failed to fetch sitemap %s: %s", url, exc)
        return None
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Unexpected error fetching sitemap %s: %s", url, exc)
        return None

    if response.status_code != 200:
        logger.info("Sitemap %s returned status %s", url, response.status_code)
        return None

    content = response.content
    # Some servers serve gzipped sitemaps with a .gz extension; httpx/lxml
    # don't auto-decompress those unless the transport does it for us via
    # content-encoding, which httpx already handles. Nothing further to do.
    return content


def _parse_xml(body: bytes) -> etree._Element | None:
    try:
        parser = etree.XMLParser(resolve_entities=False, no_network=True, recover=True)
        root = etree.fromstring(body, parser=parser)
        return root
    except etree.XMLSyntaxError as exc:
        logger.info("Malformed sitemap XML: %s", exc)
        return None
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Unexpected error parsing sitemap XML: %s", exc)
        return None
