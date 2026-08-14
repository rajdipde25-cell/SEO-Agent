"""Playwright-based rendering: JS-executed HTML, screenshots, network trace,
best-effort Core Web Vitals-ish timing, and an axe-core accessibility scan.

This module deliberately does NOT persist anything to disk/S3 — that is
evidence_store's job. `RenderResult.screenshot_bytes` /
`screenshot_mobile_bytes` are raw PNG bytes plus a suggested filename; the
caller (discovery.py, eventually the engine) is responsible for calling
evidence_store.save(...) with them.

Any failure here (navigation timeout, crashed page, axe injection failure)
must degrade gracefully: callers fall back to the raw fetcher's HTML and set
`rendered=False` on the resulting PageRecord rather than aborting the crawl.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from playwright.async_api import Browser, Page, Request, Response, TimeoutError as PlaywrightTimeoutError

from app.crawler.types import LighthouseMetrics, NetworkRequestRecord

logger = logging.getLogger(__name__)

DEFAULT_NAVIGATION_TIMEOUT_MS = 30_000
DEFAULT_NETWORK_IDLE_TIMEOUT_MS = 8_000
DESKTOP_VIEWPORT = {"width": 1366, "height": 900}
MOBILE_VIEWPORT = {"width": 390, "height": 844}
MOBILE_USER_AGENT = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)

# Injected before any page script runs so we capture paint/layout-shift
# entries from the very start of navigation, not just from whenever our
# script happens to attach.
_PERFORMANCE_OBSERVER_INIT_SCRIPT = """
(() => {
  window.__seoAgentPerf = { lcp: null, cls: 0, fcp: null };
  try {
    new PerformanceObserver((list) => {
      const entries = list.getEntries();
      const last = entries[entries.length - 1];
      if (last) window.__seoAgentPerf.lcp = last.renderTime || last.loadTime || last.startTime;
    }).observe({ type: 'largest-contentful-paint', buffered: true });
  } catch (e) {}
  try {
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        if (!entry.hadRecentInput) window.__seoAgentPerf.cls += entry.value;
      }
    }).observe({ type: 'layout-shift', buffered: true });
  } catch (e) {}
  try {
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        if (entry.name === 'first-contentful-paint') window.__seoAgentPerf.fcp = entry.startTime;
      }
    }).observe({ type: 'paint', buffered: true });
  } catch (e) {}
})();
"""


@dataclass
class RenderResult:
    success: bool
    html_rendered: str | None = None
    screenshot_bytes: bytes | None = None
    screenshot_filename: str | None = None
    screenshot_mobile_bytes: bytes | None = None
    screenshot_mobile_filename: str | None = None
    network_requests: list[NetworkRequestRecord] = field(default_factory=list)
    lighthouse: LighthouseMetrics | None = None
    axe_results: dict[str, Any] | None = None
    error: str | None = None


async def render_page(
    browser: Browser,
    url: str,
    *,
    navigation_timeout_ms: int = DEFAULT_NAVIGATION_TIMEOUT_MS,
    network_idle_timeout_ms: int = DEFAULT_NETWORK_IDLE_TIMEOUT_MS,
    filename_stem: str | None = None,
) -> RenderResult:
    """Render `url` in a fresh browser context, collecting rendered HTML,
    desktop + mobile screenshots, a network trace, best-effort CWV timings,
    and an axe-core accessibility scan.

    Returns `RenderResult(success=False, error=...)` on any failure — never
    raises. Callers should treat `success=False` as "use raw fetch data
    instead" per PageRecord's `rendered` flag.
    """
    stem = filename_stem or _slugify(url)
    network_requests: list[NetworkRequestRecord] = []

    context = None
    try:
        context = await browser.new_context(viewport=DESKTOP_VIEWPORT)
        await context.add_init_script(_PERFORMANCE_OBSERVER_INIT_SCRIPT)
        page = await context.new_page()
        _wire_network_capture(page, network_requests)

        try:
            await page.goto(url, timeout=navigation_timeout_ms, wait_until="load")
        except PlaywrightTimeoutError as exc:
            logger.info("Navigation timed out for %s: %s", url, exc)
            await context.close()
            return RenderResult(success=False, error=f"navigation_timeout: {exc}")

        await _wait_network_idle(page, network_idle_timeout_ms)

        html_rendered = await _safe_content(page)
        lighthouse = await _collect_timing_metrics(page)
        axe_results = await _run_axe(page)

        desktop_bytes = await _safe_screenshot(page)

        mobile_bytes = await _capture_mobile_screenshot(browser, url, navigation_timeout_ms)

        await context.close()

        return RenderResult(
            success=True,
            html_rendered=html_rendered,
            screenshot_bytes=desktop_bytes,
            screenshot_filename=f"{stem}_desktop.png" if desktop_bytes else None,
            screenshot_mobile_bytes=mobile_bytes,
            screenshot_mobile_filename=f"{stem}_mobile.png" if mobile_bytes else None,
            network_requests=network_requests,
            lighthouse=lighthouse,
            axe_results=axe_results,
        )
    except Exception as exc:  # pragma: no cover - defensive catch-all
        logger.warning("Rendering failed for %s: %s", url, exc)
        if context is not None:
            try:
                await context.close()
            except Exception:
                pass
        return RenderResult(success=False, error=str(exc), network_requests=network_requests)


async def _capture_mobile_screenshot(
    browser: Browser, url: str, navigation_timeout_ms: int
) -> bytes | None:
    """Separate short-lived mobile context so the desktop render's DOM/state
    isn't disturbed by a viewport change mid-flow.
    """
    mobile_context = None
    try:
        mobile_context = await browser.new_context(
            viewport=MOBILE_VIEWPORT, user_agent=MOBILE_USER_AGENT, is_mobile=True
        )
        mobile_page = await mobile_context.new_page()
        await mobile_page.goto(url, timeout=navigation_timeout_ms, wait_until="load")
        await _wait_network_idle(mobile_page, DEFAULT_NETWORK_IDLE_TIMEOUT_MS)
        screenshot = await _safe_screenshot(mobile_page)
        return screenshot
    except Exception as exc:
        logger.info("Mobile screenshot failed for %s: %s", url, exc)
        return None
    finally:
        if mobile_context is not None:
            try:
                await mobile_context.close()
            except Exception:
                pass


def _wire_network_capture(page: Page, sink: list[NetworkRequestRecord]) -> None:
    pending: dict[str, dict[str, Any]] = {}

    def on_request(request: Request) -> None:
        pending[request.url] = {
            "url": request.url,
            "method": request.method,
            "resource_type": request.resource_type,
            "start_time": request.timing.get("startTime") if request.timing else None,
        }

    def on_response(response: Response) -> None:
        try:
            request = response.request
            entry = pending.get(request.url, {
                "url": request.url,
                "method": request.method,
                "resource_type": request.resource_type,
            })
            timing = request.timing or {}
            start = timing.get("startTime")
            finish = timing.get("responseEnd")
            timing_ms = (finish - start) if isinstance(start, (int, float)) and isinstance(finish, (int, float)) else None

            record: NetworkRequestRecord = {
                "url": request.url,
                "method": request.method,
                "resource_type": request.resource_type,
                "status": response.status,
                "size_bytes": None,
                "transfer_size_bytes": None,
                "timing_ms": timing_ms,
                "from_cache": False,
            }
            sink.append(record)
        except Exception as exc:  # pragma: no cover - defensive
            logger.debug("Failed to record network response: %s", exc)

    page.on("request", on_request)
    page.on("response", on_response)


async def _wait_network_idle(page: Page, timeout_ms: int) -> None:
    try:
        await page.wait_for_load_state("networkidle", timeout=timeout_ms)
    except PlaywrightTimeoutError:
        # Best-effort only — plenty of pages have long-polling/analytics
        # connections that never go idle. Not a failure condition.
        logger.debug("networkidle wait timed out for %s; continuing anyway", page.url)
    except Exception as exc:  # pragma: no cover - defensive
        logger.debug("networkidle wait errored for %s: %s", page.url, exc)


async def _safe_content(page: Page) -> str | None:
    try:
        return await page.content()
    except Exception as exc:
        logger.info("Failed to capture rendered content for %s: %s", page.url, exc)
        return None


async def _safe_screenshot(page: Page) -> bytes | None:
    try:
        return await page.screenshot(full_page=True, type="png")
    except Exception as exc:
        logger.info("Failed to capture screenshot for %s: %s", page.url, exc)
        return None


async def _collect_timing_metrics(page: Page) -> LighthouseMetrics:
    """Best-effort CWV approximations via Navigation Timing + the
    PerformanceObserver script injected at context creation. Not a
    substitute for real Lighthouse/CrUX data — marked accordingly via
    `source`.
    """
    metrics: LighthouseMetrics = {"source": "local_playwright"}
    try:
        raw = await page.evaluate(
            """() => {
                const nav = performance.getEntriesByType('navigation')[0];
                const perf = window.__seoAgentPerf || {};
                return {
                    ttfb: nav ? nav.responseStart - nav.startTime : null,
                    fcp: perf.fcp,
                    lcp: perf.lcp,
                    cls: perf.cls,
                };
            }"""
        )
    except Exception as exc:
        logger.info("Failed to collect timing metrics for %s: %s", page.url, exc)
        return metrics

    if not isinstance(raw, dict):
        return metrics

    metrics["ttfb_ms"] = _as_float(raw.get("ttfb"))
    metrics["fcp_ms"] = _as_float(raw.get("fcp"))
    metrics["lcp_ms"] = _as_float(raw.get("lcp"))
    metrics["cls"] = _as_float(raw.get("cls"))
    # INP / total blocking time / speed index need longer observation windows
    # or a full Lighthouse run than a single best-effort page load supports;
    # left unset here deliberately rather than fabricating a number.
    return metrics


async def _run_axe(page: Page) -> dict[str, Any] | None:
    try:
        from axe_playwright_python.async_playwright import Axe

        axe = Axe()
        results = await axe.run(page)
        raw = getattr(results, "response", None)
        if raw is not None:
            return raw
        # Fall back to whatever dict-like payload the library returns.
        if isinstance(results, dict):
            return results
        return None
    except Exception as exc:
        logger.info("axe-core scan failed for %s: %s", page.url, exc)
        return None


def _as_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _slugify(url: str) -> str:
    import re

    slug = re.sub(r"^https?://", "", url)
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", slug).strip("_")
    return slug[:120] or "page"
