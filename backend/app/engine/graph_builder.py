"""Builds the internal-link graph used by the dashboard's crawl visualizations
(force-directed graph, crawl-depth map, orphan view, broken-link map).

Consumes crawled PageRecords (which already carry in_degree/out_degree/
is_orphan from the crawler) and emits:
  * per-page `link_graph_data` (persisted onto Page.link_graph_data) so the
    /scans/{id}/pages endpoint can reconstruct adjacency client-side, and
  * a scan-level `GraphSummary` (nodes/edges/orphans/broken/depth histogram).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse

from app.crawler.types import PageRecord


@dataclass
class GraphSummary:
    nodes: list[dict] = field(default_factory=list)
    edges: list[dict] = field(default_factory=list)
    orphan_urls: list[str] = field(default_factory=list)
    broken_links: list[dict] = field(default_factory=list)
    depth_histogram: dict[int, int] = field(default_factory=dict)
    total_pages: int = 0
    max_depth: int = 0


def _norm(url: str) -> str:
    """Normalize for graph identity: drop fragment, trailing slash, and scheme
    casing so links and page URLs line up."""
    try:
        p = urlparse(url)
        path = p.path.rstrip("/") or "/"
        return f"{p.scheme.lower()}://{p.netloc.lower()}{path}"
    except Exception:
        return url


def build_graph(pages: list[PageRecord]) -> tuple[dict[str, dict[str, Any]], GraphSummary]:
    """Return (per_page_link_graph_data_by_url, GraphSummary)."""
    status_by_url: dict[str, int | None] = {}
    for page in pages:
        status_by_url[_norm(page.get("final_url") or page.get("url", ""))] = page.get("status_code")

    known_urls = set(status_by_url.keys())
    inbound: dict[str, list[dict]] = {u: [] for u in known_urls}
    per_page: dict[str, dict[str, Any]] = {}
    summary = GraphSummary(total_pages=len(pages))

    # First pass: outbound edges + broken-link detection
    for page in pages:
        src = _norm(page.get("final_url") or page.get("url", ""))
        outbound: list[dict] = []
        for link in page.get("internal_links", []) or []:
            dst = _norm(link.get("href", ""))
            anchor = link.get("anchor_text", "") or ""
            outbound.append({"target": dst, "anchor_text": anchor})
            if dst in inbound:
                inbound[dst].append({"source": src, "anchor_text": anchor})
            # Broken internal link: points at a crawled URL that returned 4xx/5xx
            dst_status = status_by_url.get(dst)
            if dst_status is not None and dst_status >= 400:
                summary.broken_links.append(
                    {"source": src, "target": dst, "status_code": dst_status, "anchor_text": anchor}
                )
            summary.edges.append({"source": src, "target": dst, "anchor_text": anchor})
        per_page[src] = {"outbound": outbound}

    # Second pass: per-page rollup + nodes + histogram
    for page in pages:
        src = _norm(page.get("final_url") or page.get("url", ""))
        depth = int(page.get("depth", 0) or 0)
        in_edges = inbound.get(src, [])
        is_orphan = bool(page.get("is_orphan")) or (len(in_edges) == 0 and depth > 0)
        data = per_page.setdefault(src, {"outbound": []})
        data.update(
            {
                "url": src,
                "depth": depth,
                "in_degree": page.get("in_degree", len(in_edges)),
                "out_degree": page.get("out_degree", len(data["outbound"])),
                "is_orphan": is_orphan,
                "status_code": page.get("status_code"),
                "inbound_anchor_texts": [e["anchor_text"] for e in in_edges if e["anchor_text"]][:25],
            }
        )
        summary.nodes.append(
            {
                "id": src,
                "url": src,
                "depth": depth,
                "in_degree": data["in_degree"],
                "out_degree": data["out_degree"],
                "is_orphan": is_orphan,
                "status_code": page.get("status_code"),
            }
        )
        if is_orphan:
            summary.orphan_urls.append(src)
        summary.depth_histogram[depth] = summary.depth_histogram.get(depth, 0) + 1
        summary.max_depth = max(summary.max_depth, depth)

    return per_page, summary
