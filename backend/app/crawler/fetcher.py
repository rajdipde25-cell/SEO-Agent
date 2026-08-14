"""Raw (pre-JS) HTTP fetch layer built on httpx.

Responsible for: following redirects while recording the full chain,
capturing response headers/status/timing/body, and enforcing a global
concurrency limit (from `settings.crawler_concurrency`) so the crawler is a
polite, bounded number of simultaneous connections rather than a firehose.

This module has no opinion about robots.txt or discovery order — callers
(discovery.py) decide what to fetch and when. It just fetches safely.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field

import httpx

from app.core.ssrf_guard import SAFE_EVENT_HOOKS

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 20.0
DEFAULT_MAX_REDIRECTS = 10


@dataclass
class FetchResult:
    """Outcome of a single raw fetch, already shaped close to PageRecord's
    raw-HTTP fields so discovery.py can copy fields across with minimal glue.
    """

    url: str
    final_url: str
    status_code: int | None
    redirect_chain: list[str] = field(default_factory=list)
    headers: dict[str, str] = field(default_factory=dict)
    html_raw: str = ""
    response_time_ms: int | None = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and self.status_code is not None


class Fetcher:
    """Async HTTP client wrapper with a bounded concurrency semaphore.

    One `Fetcher` should be reused for the lifetime of a single crawl so the
    semaphore actually bounds total in-flight requests across all hosts.
    """

    def __init__(
        self,
        *,
        user_agent: str,
        concurrency: int = 5,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        max_redirects: int = DEFAULT_MAX_REDIRECTS,
    ) -> None:
        self._user_agent = user_agent
        self._semaphore = asyncio.Semaphore(max(1, concurrency))
        self._timeout = timeout
        self._max_redirects = max_redirects
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "Fetcher":
        self._client = httpx.AsyncClient(
            headers={"User-Agent": self._user_agent},
            timeout=self._timeout,
            follow_redirects=False,  # we follow manually to record the chain
            http2=True,
            event_hooks=SAFE_EVENT_HOOKS,
        )
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def fetch(self, url: str) -> FetchResult:
        """Fetch `url`, following redirects manually so `redirect_chain`
        captures every hop. Never raises: network/timeout/protocol errors are
        captured on `FetchResult.error` instead.
        """
        if self._client is None:
            raise RuntimeError("Fetcher must be used as an async context manager")

        async with self._semaphore:
            redirect_chain: list[str] = []
            current_url = url
            start = time.perf_counter()

            for _hop in range(self._max_redirects + 1):
                try:
                    response = await self._client.get(current_url)
                except httpx.HTTPError as exc:
                    # Includes BlockedURLError (SSRF guard) — a blocked
                    # redirect hop surfaces as a normal fetch failure.
                    logger.info("Fetch failed for %s: %s", current_url, exc)
                    return FetchResult(
                        url=url,
                        final_url=current_url,
                        status_code=None,
                        redirect_chain=redirect_chain,
                        error=str(exc),
                        response_time_ms=_elapsed_ms(start),
                    )
                except Exception as exc:  # pragma: no cover - defensive
                    logger.warning("Unexpected fetch error for %s: %s", current_url, exc)
                    return FetchResult(
                        url=url,
                        final_url=current_url,
                        status_code=None,
                        redirect_chain=redirect_chain,
                        error=str(exc),
                        response_time_ms=_elapsed_ms(start),
                    )

                if response.is_redirect:
                    location = response.headers.get("location")
                    if not location:
                        break
                    next_url = str(response.next_request.url) if response.next_request else location
                    redirect_chain.append(current_url)
                    current_url = next_url
                    continue

                # Terminal (non-redirect) response.
                try:
                    html_raw = response.text
                except Exception:
                    # Non-text body (e.g. binary); keep going, just no HTML.
                    html_raw = ""

                return FetchResult(
                    url=url,
                    final_url=str(response.url),
                    status_code=response.status_code,
                    redirect_chain=redirect_chain,
                    headers=dict(response.headers),
                    html_raw=html_raw,
                    response_time_ms=_elapsed_ms(start),
                )

            # Exhausted max redirects without landing on a terminal response.
            logger.info("Too many redirects for %s (chain: %s)", url, redirect_chain)
            return FetchResult(
                url=url,
                final_url=current_url,
                status_code=None,
                redirect_chain=redirect_chain,
                error="too_many_redirects",
                response_time_ms=_elapsed_ms(start),
            )


def _elapsed_ms(start: float) -> int:
    return int((time.perf_counter() - start) * 1000)
