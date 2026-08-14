"""Regression + benchmark tests for the crawl concurrency fix.

Before the fix, `run_crawl`'s discovery loop awaited `_process_page` one item
at a time regardless of `CrawlConfig.concurrency`, so `Fetcher`'s internal
semaphore never saw more than one concurrent caller. These tests stub out
network I/O (robots.txt, sitemap, and the raw fetch itself) with a
controllable artificial delay and assert:

1. Wall-clock time scales down with `concurrency` roughly as expected for a
   worker-pool crawl (the actual measured benefit of the fix).
2. The set of crawled pages and computed link-graph metrics (in_degree,
   out_degree, is_orphan) are identical regardless of concurrency — the fix
   changes *how fast* pages are crawled, not *what* gets crawled.
"""

from __future__ import annotations

import asyncio
import time

import pytest

from app.crawler import discovery
from app.crawler.fetcher import FetchResult
from app.crawler.robots import RobotsPolicy

FETCH_DELAY_SECONDS = 0.05


def _make_fake_fetcher(delay: float, html_by_url: dict[str, str]):
    class FakeFetcher:
        def __init__(self, *, user_agent: str, concurrency: int) -> None:
            self.user_agent = user_agent
            self.concurrency = concurrency

        async def __aenter__(self) -> "FakeFetcher":
            return self

        async def __aexit__(self, *exc_info: object) -> None:
            return None

        async def fetch(self, url: str) -> FetchResult:
            await asyncio.sleep(delay)
            return FetchResult(
                url=url,
                final_url=url,
                status_code=200,
                headers={"content-type": "text/html"},
                html_raw=html_by_url.get(url, "<html><body></body></html>"),
                response_time_ms=int(delay * 1000),
            )

    return FakeFetcher


def _patch_network(monkeypatch: pytest.MonkeyPatch, fake_fetcher_cls) -> None:
    async def _fake_robots_policy(*args, **kwargs) -> RobotsPolicy:
        return RobotsPolicy(origin="https://example.com", fetched=False)

    async def _fake_sitemap_urls(*args, **kwargs) -> list[str]:
        return []

    monkeypatch.setattr(discovery, "fetch_robots_policy", _fake_robots_policy)
    monkeypatch.setattr(discovery, "fetch_sitemap_urls", _fake_sitemap_urls)
    monkeypatch.setattr(discovery, "Fetcher", fake_fetcher_cls)


def _linear_link_graph_html(n_children: int) -> dict[str, str]:
    """Root page links to `n_children` independent leaf pages with no further
    outbound links, all on the same domain."""
    links = "".join(f'<a href="https://example.com/page{i}">p{i}</a>' for i in range(n_children))
    html_by_url = {"https://example.com/": f"<html><body>{links}</body></html>"}
    for i in range(n_children):
        html_by_url[f"https://example.com/page{i}"] = "<html><body>leaf</body></html>"
    return html_by_url


@pytest.mark.asyncio
async def test_higher_concurrency_is_substantially_faster(monkeypatch: pytest.MonkeyPatch) -> None:
    n_children = 20
    html_by_url = _linear_link_graph_html(n_children)
    fake_fetcher_cls = _make_fake_fetcher(FETCH_DELAY_SECONDS, html_by_url)
    _patch_network(monkeypatch, fake_fetcher_cls)

    config_sequential = discovery.CrawlConfig(
        root_url="https://example.com/", concurrency=1, render_pages=False, max_pages=50
    )
    start = time.perf_counter()
    result_sequential = await discovery.run_crawl(config_sequential)
    sequential_elapsed = time.perf_counter() - start

    config_concurrent = discovery.CrawlConfig(
        root_url="https://example.com/", concurrency=10, render_pages=False, max_pages=50
    )
    start = time.perf_counter()
    result_concurrent = await discovery.run_crawl(config_concurrent)
    concurrent_elapsed = time.perf_counter() - start

    # Both crawls must find the same 21 pages regardless of speed.
    assert len(result_sequential.pages) == n_children + 1
    assert len(result_concurrent.pages) == n_children + 1

    # Measured benefit: with 10 workers, the 20 leaf fetches complete in ~2
    # batches instead of 20 sequential steps. Use a generous 3x threshold so
    # the assertion is robust to CI scheduling jitter while still failing on
    # the old fully-sequential implementation (which shows ~1x, not >3x).
    assert concurrent_elapsed < sequential_elapsed / 3, (
        f"expected concurrency=10 to be >3x faster than concurrency=1 "
        f"(sequential={sequential_elapsed:.3f}s, concurrent={concurrent_elapsed:.3f}s)"
    )


@pytest.mark.asyncio
async def test_concurrency_does_not_change_crawl_results(monkeypatch: pytest.MonkeyPatch) -> None:
    html_by_url = {
        "https://example.com/": '<html><body><a href="https://example.com/a">a</a><a href="https://example.com/b">b</a></body></html>',
        "https://example.com/a": '<html><body><a href="https://example.com/c">c</a></body></html>',
        "https://example.com/b": '<html><body><a href="https://example.com/c">c</a></body></html>',
        "https://example.com/c": "<html><body>leaf</body></html>",
    }
    fake_fetcher_cls = _make_fake_fetcher(0.0, html_by_url)
    _patch_network(monkeypatch, fake_fetcher_cls)

    config_sequential = discovery.CrawlConfig(
        root_url="https://example.com/", concurrency=1, render_pages=False, max_pages=50
    )
    result_sequential = await discovery.run_crawl(config_sequential)

    fake_fetcher_cls = _make_fake_fetcher(0.0, html_by_url)
    _patch_network(monkeypatch, fake_fetcher_cls)
    config_concurrent = discovery.CrawlConfig(
        root_url="https://example.com/", concurrency=4, render_pages=False, max_pages=50
    )
    result_concurrent = await discovery.run_crawl(config_concurrent)

    def _by_url(pages):
        return {p["final_url"]: p for p in pages}

    seq_by_url = _by_url(result_sequential.pages)
    conc_by_url = _by_url(result_concurrent.pages)

    assert set(seq_by_url) == set(conc_by_url) == {
        "https://example.com/",
        "https://example.com/a",
        "https://example.com/b",
        "https://example.com/c",
    }

    for url in seq_by_url:
        assert seq_by_url[url]["in_degree"] == conc_by_url[url]["in_degree"], url
        assert seq_by_url[url]["out_degree"] == conc_by_url[url]["out_degree"], url
        assert seq_by_url[url]["is_orphan"] == conc_by_url[url]["is_orphan"], url

    # "c" is linked from both "a" and "b" -> in_degree 2 regardless of order.
    assert seq_by_url["https://example.com/c"]["in_degree"] == 2
