"""The PageRecord contract: the exact shape of each entry in
ScanContext.pages (see app.audits.base.ScanContext).

The crawler (app.crawler.*) is the only thing that PRODUCES these. Every
audit plugin only ever READS them. If a plugin needs a field that isn't
here, add it here first and update the crawler — never invent a
side-channel.
"""

from __future__ import annotations

from typing import TypedDict


class LinkRecord(TypedDict):
    href: str
    anchor_text: str


class ImageRecord(TypedDict):
    src: str
    alt: str | None


class HeadingRecord(TypedDict):
    level: int
    text: str


class NetworkRequestRecord(TypedDict, total=False):
    url: str
    method: str
    resource_type: str  # "document" | "script" | "stylesheet" | "image" | "font" | "xhr" | ...
    status: int | None
    size_bytes: int | None
    transfer_size_bytes: int | None
    timing_ms: float | None
    from_cache: bool


class LighthouseMetrics(TypedDict, total=False):
    lcp_ms: float | None
    cls: float | None
    inp_ms: float | None
    fcp_ms: float | None
    ttfb_ms: float | None
    total_blocking_time_ms: float | None
    speed_index_ms: float | None
    source: str  # "local_playwright" | "pagespeed_api"


class PageRecord(TypedDict, total=False):
    url: str
    final_url: str
    status_code: int | None
    redirect_chain: list[str]
    depth: int
    discovered_via: str | None
    in_sitemap: bool

    headers: dict[str, str]
    html_raw: str
    html_rendered: str | None
    rendered: bool

    title: str | None
    meta_description: str | None
    canonical: str | None
    lang: str | None
    viewport_meta: str | None
    robots_meta: str | None

    internal_links: list[LinkRecord]
    external_links: list[LinkRecord]
    images: list[ImageRecord]
    headings: list[HeadingRecord]
    structured_data: list[dict]  # extruct output: JSON-LD / microdata / RDFa items

    screenshot_path: str | None
    screenshot_mobile_path: str | None
    lighthouse: LighthouseMetrics | None
    network_requests: list[NetworkRequestRecord] | None
    response_time_ms: int | None

    word_count: int | None
    text_content: str | None
    axe_results: dict | None  # raw axe-core violations payload
    security_headers: dict[str, str] | None

    is_orphan: bool
    in_degree: int
    out_degree: int
