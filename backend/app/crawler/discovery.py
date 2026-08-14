"""Crawl orchestration: BFS discovery, sitemap seeding, robots filtering,
raw + rendered fetch, HTML extraction, and link-graph metrics.

This is the only module that assembles a full `list[PageRecord]` — every
other crawler module produces a narrower piece (robots policy, sitemap URLs,
a single raw fetch, a single render). `run_crawl()` is the public entry
point that `ScanContext.pages` is built from.

Rendering is controlled by `CrawlConfig.render_pages` (master on/off) and
`CrawlConfig.render_sample_rate` (0.0–1.0 fraction). Root and sitemap pages
are always rendered when rendering is enabled; inner pages are sampled
deterministically via MD5 hash so the same URL always gets the same decision.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
import hashlib
import logging
from dataclasses import dataclass, field
from urllib.parse import urldefrag, urljoin, urlparse

import extruct
import httpx
import tldextract
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

from app.core.ssrf_guard import SAFE_EVENT_HOOKS
from app.crawler.fetcher import Fetcher
from app.crawler.renderer import render_page
from app.crawler.robots import fetch_robots_policy
from app.crawler.sitemap import fetch_sitemap_urls
from app.crawler.types import (
    HeadingRecord,
    ImageRecord,
    LinkRecord,
    PageRecord,
)

logger = logging.getLogger(__name__)

_SKIP_EXTENSIONS = (
    ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".ico",
    ".css", ".js", ".mjs", ".json", ".xml", ".zip", ".rar", ".7z",
    ".mp4", ".mp3", ".avi", ".mov", ".woff", ".woff2", ".ttf", ".eot",
    ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
)


@dataclass
class CrawlConfig:
    root_url: str
    max_pages: int = 500
    max_depth: int = 8
    concurrency: int = 5
    user_agent: str = "WebsiteIntelligencePlatformBot/1.0"
    respect_robots_txt: bool = True
    render_pages: bool = True
    # Fraction of non-root, non-sitemap pages to render (0.0–1.0).
    # 1.0 = render all (default, backward-compatible); 0.2 is a safe default
    # for large crawls. Root and sitemap pages are always rendered regardless.
    render_sample_rate: float = 1.0
    # Optional callback invoked after each page is successfully crawled.
    # Receives the current total page count. Use for live progress updates.
    on_page_crawled: Callable[[int], Awaitable[None]] | None = None
    # Hard ceiling on how long a single page may take to process (fetch +
    # parse + optional render). If a page wedges past this, it's abandoned and
    # the crawl moves on — without this a single unresponsive page (heavy JS /
    # anti-bot sites) can park a worker forever and hang the whole crawl.
    per_page_timeout_s: float = 45.0
    # Overall wall-clock ceiling for the crawl loop as a whole. When it trips,
    # the crawl stops with whatever pages it has gathered rather than hanging.
    overall_timeout_s: float = 900.0


@dataclass
class _QueueItem:
    url: str
    depth: int
    discovered_via: str


@dataclass
class _CrawlState:
    visited: set[str] = field(default_factory=set)
    queued: set[str] = field(default_factory=set)
    sitemap_urls: set[str] = field(default_factory=set)


@dataclass
class PageScreenshots:
    """Raw screenshot bytes for one rendered page, keyed by the page's final
    URL in `CrawlResult.screenshots`. PageRecord itself only carries the
    *suggested* filenames (`screenshot_path` / `screenshot_mobile_path`) per
    the shared contract — evidence_store is expected to call `.save(...)`
    with these bytes and is the thing that turns a suggested filename into a
    real persisted artifact/URL.
    """

    desktop_bytes: bytes | None
    desktop_filename: str | None
    mobile_bytes: bytes | None
    mobile_filename: str | None


@dataclass
class CrawlResult:
    pages: list[PageRecord]
    # Keyed by PageRecord["final_url"]. Only present for pages that were
    # actually rendered and produced at least one screenshot.
    screenshots: dict[str, PageScreenshots] = field(default_factory=dict)


async def run_crawl(config: CrawlConfig) -> CrawlResult:
    """Run a full crawl starting at `config.root_url` and return every
    successfully-processed page as a `PageRecord`, plus a side-channel of
    raw screenshot bytes for evidence_store to persist. A single page's
    failure never aborts the crawl — it's logged and skipped.
    """
    registered_domain = _registered_domain(config.root_url)
    state = _CrawlState()

    async with httpx.AsyncClient(
        headers={"User-Agent": config.user_agent},
        timeout=15.0,
        follow_redirects=True,
        event_hooks=SAFE_EVENT_HOOKS,
    ) as seed_client:
        robots_policy = await fetch_robots_policy(
            _origin(config.root_url), user_agent=config.user_agent, client=seed_client
        )
        sitemap_seed_urls = list(robots_policy.get_sitemap_urls())
        if not sitemap_seed_urls:
            sitemap_seed_urls = [urljoin(_origin(config.root_url) + "/", "sitemap.xml")]

        for sitemap_url in sitemap_seed_urls:
            urls = await fetch_sitemap_urls(
                sitemap_url, user_agent=config.user_agent, client=seed_client
            )
            for url in urls:
                if _same_registered_domain(url, registered_domain):
                    state.sitemap_urls.add(_normalize_url(url))

    root_item = _QueueItem(url=_normalize_url(config.root_url), depth=0, discovered_via="root")
    work_queue: asyncio.Queue[_QueueItem] = asyncio.Queue()
    work_queue.put_nowait(root_item)
    state.queued.add(root_item.url)

    for sitemap_url in state.sitemap_urls:
        if sitemap_url not in state.queued and len(state.queued) < config.max_pages:
            work_queue.put_nowait(_QueueItem(url=sitemap_url, depth=1, discovered_via="sitemap"))
            state.queued.add(sitemap_url)

    pages: list[PageRecord] = []
    screenshots: dict[str, PageScreenshots] = {}

    playwright_ctx = None
    browser = None
    if config.render_pages:
        try:
            playwright_ctx = await async_playwright().start()
            browser = await playwright_ctx.chromium.launch(headless=True)
        except Exception as exc:
            logger.warning("Failed to launch Playwright browser; continuing raw-only: %s", exc)
            browser = None

    try:
        async with Fetcher(
            user_agent=config.user_agent, concurrency=config.concurrency
        ) as fetcher:

            async def _worker() -> None:
                # Runs until cancelled. `work_queue.join()` (below) only returns
                # once every put item has been task_done()'d, so by the time we
                # cancel these workers they're all parked on `.get()` with no
                # work left — cancellation never interrupts mid-page processing.
                while True:
                    item = await work_queue.get()
                    try:
                        if len(pages) >= config.max_pages:
                            # Cap already reached by another worker; drain
                            # without processing so join() can still complete.
                            continue

                        state.visited.add(item.url)

                        if item.depth > config.max_depth:
                            continue

                        if config.respect_robots_txt and not robots_policy.is_allowed(
                            item.url, config.user_agent
                        ):
                            logger.info("Skipping %s: disallowed by robots.txt", item.url)
                            continue

                        try:
                            page_record, discovered_links, page_screenshots = await asyncio.wait_for(
                                _process_page(
                                    item=item,
                                    fetcher=fetcher,
                                    browser=browser,
                                    registered_domain=registered_domain,
                                    in_sitemap=item.url in state.sitemap_urls,
                                    render=config.render_pages and browser is not None,
                                    render_sample_rate=config.render_sample_rate,
                                ),
                                timeout=config.per_page_timeout_s,
                            )
                        except asyncio.TimeoutError:
                            logger.warning(
                                "Timed out after %.0fs processing %s; skipping",
                                config.per_page_timeout_s, item.url,
                            )
                            continue
                        except Exception as exc:  # pragma: no cover - defensive
                            logger.warning("Failed to process %s, skipping: %s", item.url, exc)
                            continue

                        if page_record is not None:
                            pages.append(page_record)
                            if page_screenshots is not None and page_record.get("final_url"):
                                screenshots[page_record["final_url"]] = page_screenshots
                            if config.on_page_crawled is not None:
                                try:
                                    await config.on_page_crawled(len(pages))
                                except Exception as cb_exc:
                                    logger.debug("on_page_crawled callback error: %s", cb_exc)

                        if item.depth < config.max_depth and len(pages) < config.max_pages:
                            for link_url in discovered_links:
                                normalized = _normalize_url(link_url)
                                if normalized in state.queued or normalized in state.visited:
                                    continue
                                if not _same_registered_domain(normalized, registered_domain):
                                    continue
                                if _has_skippable_extension(normalized):
                                    continue
                                if len(state.queued) >= config.max_pages:
                                    break
                                state.queued.add(normalized)
                                work_queue.put_nowait(
                                    _QueueItem(url=normalized, depth=item.depth + 1, discovered_via="link")
                                )
                    finally:
                        work_queue.task_done()

            # A pool of `concurrency` workers pulling from the same queue is
            # what actually lets `Fetcher`'s internal semaphore (also sized to
            # `concurrency`) bound real concurrent in-flight requests, instead
            # of the semaphore permitting N but only ever seeing 1 caller.
            worker_tasks = [
                asyncio.create_task(_worker()) for _ in range(max(1, config.concurrency))
            ]
            try:
                await asyncio.wait_for(work_queue.join(), timeout=config.overall_timeout_s)
            except asyncio.TimeoutError:
                logger.warning(
                    "Crawl exceeded overall timeout of %.0fs at %d pages; "
                    "stopping with pages gathered so far.",
                    config.overall_timeout_s, len(pages),
                )
            finally:
                for task in worker_tasks:
                    task.cancel()
                await asyncio.gather(*worker_tasks, return_exceptions=True)
    finally:
        if browser is not None:
            try:
                await browser.close()
            except Exception:
                pass
        if playwright_ctx is not None:
            try:
                await playwright_ctx.stop()
            except Exception:
                pass

    _compute_link_graph_metrics(pages)
    return CrawlResult(pages=pages, screenshots=screenshots)


def _should_render(url: str, depth: int, in_sitemap: bool, sample_rate: float) -> bool:
    """Deterministic render sampling — same URL always gets the same decision.

    Root (depth=0) and sitemap pages are always rendered so CWV and
    accessibility checks have coverage on the most important pages. All other
    pages are sampled via an MD5 bucket so the decision is stable across
    repeated crawls of the same site.
    """
    if sample_rate >= 1.0:
        return True
    if depth == 0 or in_sitemap:
        return True  # root + sitemap always rendered for full CWV coverage
    if sample_rate <= 0.0:
        return False
    bucket = int(hashlib.md5(url.encode()).hexdigest(), 16) % 100
    return bucket < int(sample_rate * 100)


async def _process_page(
    *,
    item: _QueueItem,
    fetcher: Fetcher,
    browser: object | None,
    registered_domain: str,
    in_sitemap: bool,
    render: bool,
    render_sample_rate: float = 1.0,
) -> tuple[PageRecord | None, list[str], PageScreenshots | None]:
    fetch_result = await fetcher.fetch(item.url)

    if not fetch_result.ok:
        logger.info("Raw fetch failed for %s: %s", item.url, fetch_result.error)
        page_record: PageRecord = {
            "url": item.url,
            "final_url": fetch_result.final_url,
            "status_code": fetch_result.status_code,
            "redirect_chain": fetch_result.redirect_chain,
            "depth": item.depth,
            "discovered_via": item.discovered_via,
            "in_sitemap": in_sitemap,
            "headers": {},
            "html_raw": "",
            "html_rendered": None,
            "rendered": False,
            "response_time_ms": fetch_result.response_time_ms,
        }
        return page_record, [], None

    # BeautifulSoup parsing + extruct structured-data extraction are CPU-bound
    # and synchronous; offloading to a thread keeps the event loop free to
    # progress other pages' concurrent fetches instead of serializing on parse.
    extracted = await asyncio.to_thread(
        _parse_page_html, fetch_result.html_raw or "", fetch_result.final_url, registered_domain
    )
    discovered_link_urls = extracted.pop("_all_link_urls")

    page_record = {
        "url": item.url,
        "final_url": fetch_result.final_url,
        "status_code": fetch_result.status_code,
        "redirect_chain": fetch_result.redirect_chain,
        "depth": item.depth,
        "discovered_via": item.discovered_via,
        "in_sitemap": in_sitemap,
        "headers": fetch_result.headers,
        "html_raw": fetch_result.html_raw,
        "html_rendered": None,
        "rendered": False,
        "response_time_ms": fetch_result.response_time_ms,
        "security_headers": _extract_security_headers(fetch_result.headers),
        **extracted,
    }

    is_html = _looks_like_html(fetch_result.headers, fetch_result.html_raw)
    page_screenshots: PageScreenshots | None = None

    should_render = (
        render
        and browser is not None
        and is_html
        and _should_render(fetch_result.final_url, item.depth, in_sitemap, render_sample_rate)
    )
    if should_render:
        render_result = await render_page(browser, fetch_result.final_url)
        if render_result.success:
            page_record["html_rendered"] = render_result.html_rendered
            page_record["rendered"] = True
            page_record["lighthouse"] = render_result.lighthouse
            page_record["network_requests"] = render_result.network_requests
            page_record["axe_results"] = render_result.axe_results
            page_record["screenshot_path"] = render_result.screenshot_filename
            page_record["screenshot_mobile_path"] = render_result.screenshot_mobile_filename
            # Screenshot *bytes* are not part of the PageRecord contract (only
            # the suggested filenames are). The raw bytes are surfaced via
            # CrawlResult.screenshots, keyed by final_url, for evidence_store
            # to persist — see PageScreenshots docstring.
            if render_result.screenshot_bytes or render_result.screenshot_mobile_bytes:
                page_screenshots = PageScreenshots(
                    desktop_bytes=render_result.screenshot_bytes,
                    desktop_filename=render_result.screenshot_filename,
                    mobile_bytes=render_result.screenshot_mobile_bytes,
                    mobile_filename=render_result.screenshot_mobile_filename,
                )
        else:
            logger.info("Render failed for %s: %s", fetch_result.final_url, render_result.error)
            page_record["rendered"] = False

    return page_record, discovered_link_urls, page_screenshots


def _parse_page_html(html: str, base_url: str, registered_domain: str) -> dict:
    """Synchronous, CPU-bound entry point (BeautifulSoup parse + extruct
    extraction) meant to be called via `asyncio.to_thread`."""
    soup = BeautifulSoup(html, "lxml")
    return _extract_from_soup(soup, base_url=base_url, registered_domain=registered_domain)


def _extract_from_soup(soup: BeautifulSoup, *, base_url: str, registered_domain: str) -> dict:
    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else None

    meta_description = _get_meta_content(soup, "description")
    robots_meta = _get_meta_content(soup, "robots")
    viewport_meta = _get_meta_content(soup, "viewport")

    canonical_tag = soup.find("link", rel=lambda v: v and "canonical" in v)
    canonical = urljoin(base_url, canonical_tag["href"]) if canonical_tag and canonical_tag.get("href") else None

    html_tag = soup.find("html")
    lang = html_tag.get("lang") if html_tag else None

    internal_links: list[LinkRecord] = []
    external_links: list[LinkRecord] = []
    all_link_urls: list[str] = []

    viewport_meta = _get_meta_content(soup, "viewport")

    canonical_tag = soup.find("link", rel=lambda v: v and "canonical" in v)
    canonical = urljoin(base_url, canonical_tag["href"]) if canonical_tag and canonical_tag.get("href") else None

    html_tag = soup.find("html")
    lang = html_tag.get("lang") if html_tag else None

    internal_links: list[LinkRecord] = []
    external_links: list[LinkRecord] = []
    all_link_urls: list[str] = []

    for a_tag in soup.find_all("a", href=True):
        href = a_tag["href"].strip()
        if not href or href.startswith("#") or href.startswith("mailto:") or href.startswith("tel:") or href.startswith("javascript:"):
            continue
        absolute = urldefrag(urljoin(base_url, href))[0]
        anchor_text = a_tag.get_text(strip=True)
        link_record: LinkRecord = {"href": absolute, "anchor_text": anchor_text}

        if _same_registered_domain(absolute, registered_domain):
            internal_links.append(link_record)
            all_link_urls.append(absolute)
        else:
            external_links.append(link_record)

    images: list[ImageRecord] = [
        {"src": urljoin(base_url, img.get("src", "")), "alt": img.get("alt")}
        for img in soup.find_all("img")
        if img.get("src")
    ]

    headings: list[HeadingRecord] = []
    for level in range(1, 7):
        for tag in soup.find_all(f"h{level}"):
            text = tag.get_text(strip=True)
            if text:
                headings.append({"level": level, "text": text})

    text_content = _extract_visible_text(soup)
    word_count = len(text_content.split()) if text_content else 0

    structured_data = _extract_structured_data(soup, base_url)

    return {
        "title": title,
        "meta_description": meta_description,
        "canonical": canonical,
        "lang": lang,
        "viewport_meta": viewport_meta,
        "robots_meta": robots_meta,
        "internal_links": internal_links,
        "external_links": external_links,
        "images": images,
        "headings": headings,
        "structured_data": structured_data,
        "word_count": word_count,
        "text_content": text_content,
        "_all_link_urls": all_link_urls,
    }


def _extract_visible_text(soup: BeautifulSoup) -> str:
    # Work on a copy so we don't mutate the soup used elsewhere for links/images.
    clone = BeautifulSoup(str(soup), "lxml")
    for tag in clone(["script", "style", "noscript", "template"]):
        tag.decompose()
    text = clone.get_text(separator=" ", strip=True)
    return " ".join(text.split())


def _extract_structured_data(soup: BeautifulSoup, base_url: str) -> list[dict]:
    try:
        data = extruct.extract(
            str(soup), base_url=base_url, syntaxes=["json-ld", "microdata", "rdfa"]
        )
    except Exception as exc:
        logger.info("extruct structured-data extraction failed for %s: %s", base_url, exc)
        return []

    items: list[dict] = []
    for syntax in ("json-ld", "microdata", "rdfa"):
        for entry in data.get(syntax, []) or []:
            if isinstance(entry, dict):
                items.append({"syntax": syntax, **entry})
    return items


def _get_meta_content(soup: BeautifulSoup, name: str) -> str | None:
    tag = soup.find("meta", attrs={"name": name})
    if tag and tag.get("content"):
        return tag["content"].strip()
    return None


def _extract_security_headers(headers: dict[str, str]) -> dict[str, str]:
    wanted = (
        "strict-transport-security",
        "content-security-policy",
        "x-content-type-options",
        "x-frame-options",
        "referrer-policy",
        "permissions-policy",
        "x-xss-protection",
    )
    lowered = {k.lower(): v for k, v in headers.items()}
    return {name: lowered[name] for name in wanted if name in lowered}


def _looks_like_html(headers: dict[str, str], html_raw: str) -> bool:
    content_type = next((v for k, v in headers.items() if k.lower() == "content-type"), "")
    if content_type:
        return "html" in content_type.lower()
    return bool(html_raw)


def _has_skippable_extension(url: str) -> bool:
    path = urlparse(url).path.lower()
    return path.endswith(_SKIP_EXTENSIONS)


def _origin(url: str) -> str:
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


def _normalize_url(url: str) -> str:
    without_fragment, _ = urldefrag(url)
    parsed = urlparse(without_fragment)
    # Normalize trailing slash on bare-path URLs so "/" and "" don't create
    # duplicate queue entries; leave deeper paths untouched.
    path = parsed.path or "/"
    return parsed._replace(path=path).geturl()


def _registered_domain(url: str) -> str:
    extracted = tldextract.extract(url)
    return ".".join(part for part in (extracted.domain, extracted.suffix) if part)


def _same_registered_domain(url: str, registered_domain: str) -> bool:
    try:
        return _registered_domain(url) == registered_domain
    except Exception:
        return False


def _compute_link_graph_metrics(pages: list[PageRecord]) -> None:
    """Populate `is_orphan`, `in_degree`, `out_degree` across the final set
    of crawled pages using each page's `internal_links`.
    """
    url_set = {p["url"] for p in pages if p.get("url")}
    final_url_set = {p["final_url"] for p in pages if p.get("final_url")}
    known_urls = url_set | final_url_set

    in_degree: dict[str, int] = {url: 0 for url in known_urls}

    for page in pages:
        out_links = page.get("internal_links") or []
        out_degree = 0
        for link in out_links:
            href = link.get("href")
            if href in known_urls:
                out_degree += 1
                in_degree[href] = in_degree.get(href, 0) + 1
        page["out_degree"] = out_degree

    for page in pages:
        target_keys = [page.get("url"), page.get("final_url")]
        degree = max((in_degree.get(key, 0) for key in target_keys if key), default=0)
        page["in_degree"] = degree
        page["is_orphan"] = degree == 0 and page.get("discovered_via") != "root"

def _same_registered_domain(url: str, registered_domain: str) -> bool:
    try:
        return _registered_domain(url) == registered_domain
    except Exception:
        return False


def _compute_link_graph_metrics(pages: list[PageRecord]) -> None:
    """Populate `is_orphan`, `in_degree`, `out_degree` across the final set
    of crawled pages using each page's `internal_links`.
    """
    url_set = {p["url"] for p in pages if p.get("url")}
    final_url_set = {p["final_url"] for p in pages if p.get("final_url")}
    known_urls = url_set | final_url_set

    in_degree: dict[str, int] = {url: 0 for url in known_urls}

    for page in pages:
        out_links = page.get("internal_links") or []
        out_degree = 0
        for link in out_links:
            href = link.get("href")
            if href in known_urls:
                out_degree += 1
                in_degree[href] = in_degree.get(href, 0) + 1
        page["out_degree"] = out_degree

    for page in pages:
        target_keys = [page.get("url"), page.get("final_url")]
        degree = max((in_degree.get(key, 0) for key in target_keys if key), default=0)
        page["in_degree"] = degree
        page["is_orphan"] = degree == 0 and page.get("discovered_via") != "root"