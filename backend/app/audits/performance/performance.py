"""Performance audit based on the network waterfall captured by the renderer.

Deterministic where it inspects concrete response bytes/headers (compression,
caching, oversized assets, render-blocking counts). Distinct from Core Web
Vitals: this looks at *causes* (asset weight, missing compression) rather than
the CWV *outcomes* (LCP/CLS/INP).
"""

from __future__ import annotations

from collections import defaultdict

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.audits.common import dedup_cap, header_get, page_url
from app.core.enums import Severity

LARGE_IMAGE_BYTES = 300 * 1024
LARGE_SCRIPT_BYTES = 250 * 1024
HEAVY_PAGE_BYTES = 3 * 1024 * 1024
RENDER_BLOCKING_LIMIT = 5


@register_plugin
class PerformancePlugin(AuditPlugin):
    plugin_id = "performance"
    display_name = "Performance"

    def run(self, context: ScanContext) -> list[Issue]:
        issues: list[Issue] = []
        uncompressed: dict[str, list[str]] = defaultdict(list)   # page -> asset urls
        no_cache_pages: list[str] = []
        heavy_pages: list[tuple[str, int]] = []
        oversized_assets: list[tuple[str, str, int]] = []       # page, asset, bytes
        render_blocking: list[tuple[str, int]] = []

        for page in context.pages:
            reqs = page.get("network_requests")
            if not reqs:
                continue
            url = page_url(page)
            total_bytes = 0
            blocking = 0
            for r in reqs:
                size = r.get("transfer_size_bytes") or r.get("size_bytes") or 0
                total_bytes += size
                rtype = (r.get("resource_type") or "").lower()
                asset_url = r.get("url", "")

                # Oversized assets
                if rtype == "image" and size > LARGE_IMAGE_BYTES:
                    oversized_assets.append((url, asset_url, size))
                elif rtype == "script" and size > LARGE_SCRIPT_BYTES:
                    oversized_assets.append((url, asset_url, size))

                # Render-blocking heuristic: CSS + non-async scripts in the document head
                if rtype in ("stylesheet", "script") and not r.get("from_cache"):
                    blocking += 1

            if total_bytes > HEAVY_PAGE_BYTES:
                heavy_pages.append((url, total_bytes))
            if blocking > RENDER_BLOCKING_LIMIT:
                render_blocking.append((url, blocking))

            # Compression + caching from the document response headers
            headers = page.get("headers") or {}
            enc = (header_get(headers, "content-encoding") or "").lower()
            if not enc or ("gzip" not in enc and "br" not in enc and "deflate" not in enc):
                uncompressed["_doc"].append(url)
            cache = header_get(headers, "cache-control") or ""
            if not cache or "no-store" in cache.lower():
                no_cache_pages.append(url)

        if oversized_assets:
            urls, trunc = dedup_cap([a[0] for a in oversized_assets])
            issues.append(
                Issue(
                    rule_id="perf.oversized_assets",
                    category=self.plugin_id,
                    title=f"Oversized assets on {len(urls)} page(s)",
                    description="Large images or scripts inflate page weight and slow loading.",
                    evidence=[
                        Evidence(
                            description=f"{bytes_:,} bytes: {asset}",
                            raw_data={"bytes": bytes_, "on_page": pg},
                            source_url=pg,
                        )
                        for pg, asset, bytes_ in sorted(oversized_assets, key=lambda t: -t[2])[:12]
                    ],
                    affected_urls=urls,
                    severity=Severity.MEDIUM,
                    business_impact="Heavy assets increase load time and data usage, raising bounce rates on slower connections.",
                    seo_impact="Larger transfers worsen LCP and mobile performance, indirectly affecting rankings.",
                    confidence_score=0.9,
                    implementation_guidance="Compress and resize images to WebP/AVIF, code-split and minify JS, and lazy-load offscreen media.",
                    google_doc_url="https://web.dev/articles/optimize-lcp",
                    tech_stack_guidance={
                        "nextjs": "Use next/image for automatic resizing/formats and dynamic import() to split large bundles.",
                        "wordpress": "Add an image-optimization plugin (WebP) and asset minification/concatenation.",
                        "shopify": "Use Shopify's image_url filter with width params and defer large app scripts.",
                        "manual": "Serve responsive images (srcset), convert to WebP/AVIF, and minify/tree-shake JS bundles.",
                    },
                )
            )

        if uncompressed["_doc"]:
            urls, _ = dedup_cap(uncompressed["_doc"])
            issues.append(
                Issue(
                    rule_id="perf.no_text_compression",
                    category=self.plugin_id,
                    title=f"Text compression missing on {len(urls)} document response(s)",
                    description="HTML responses were served without gzip/brotli/deflate compression.",
                    evidence=[Evidence(description=f"No content-encoding on {u}", source_url=u) for u in urls[:12]],
                    affected_urls=urls,
                    severity=Severity.MEDIUM,
                    business_impact="Uncompressed responses transfer more bytes than necessary, slowing every visit.",
                    seo_impact="Slower transfers degrade page-speed signals and crawl efficiency.",
                    confidence_score=0.95,
                    implementation_guidance="Enable Brotli or gzip compression for text responses (HTML/CSS/JS/JSON) at the server or CDN.",
                    google_doc_url="https://web.dev/articles/reduce-network-payloads-using-text-compression",
                    tech_stack_guidance={
                        "wordpress": "Enable gzip/Brotli at the web server or via your caching plugin/CDN.",
                        "manual": "Turn on Brotli/gzip in nginx/Apache or your CDN's compression settings.",
                    },
                )
            )

        if no_cache_pages:
            urls, _ = dedup_cap(no_cache_pages)
            issues.append(
                Issue(
                    rule_id="perf.missing_caching",
                    category=self.plugin_id,
                    title=f"Weak/missing caching headers on {len(urls)} page(s)",
                    description="Responses lacked an effective Cache-Control policy (missing or no-store).",
                    evidence=[Evidence(description=f"Cache-Control ineffective on {u}", source_url=u) for u in urls[:12]],
                    affected_urls=urls,
                    severity=Severity.LOW,
                    business_impact="Without caching, repeat visitors re-download assets, increasing load times and bandwidth cost.",
                    seo_impact="Caching improves perceived speed and reduces server load during crawls.",
                    confidence_score=0.85,
                    implementation_guidance="Set Cache-Control with sensible max-age for static assets and validate with ETag/Last-Modified for HTML.",
                    google_doc_url="https://web.dev/articles/http-cache",
                    tech_stack_guidance={"manual": "Configure Cache-Control/ETag headers at the server/CDN; use long max-age + immutable for fingerprinted assets."},
                )
            )

        if heavy_pages:
            urls, _ = dedup_cap([p[0] for p in heavy_pages])
            issues.append(
                Issue(
                    rule_id="perf.heavy_page_weight",
                    category=self.plugin_id,
                    title=f"Excessive total page weight on {len(urls)} page(s)",
                    description="Total transferred bytes exceeded 3MB, which is heavy for mobile users.",
                    evidence=[
                        Evidence(description=f"{b/1024/1024:.1f}MB total at {u}", raw_data={"bytes": b}, source_url=u)
                        for u, b in sorted(heavy_pages, key=lambda t: -t[1])[:12]
                    ],
                    affected_urls=urls,
                    severity=Severity.MEDIUM,
                    business_impact="Heavy pages are slow and costly on mobile data, increasing abandonment.",
                    seo_impact="Page weight correlates with poor CWV and mobile performance signals.",
                    confidence_score=0.9,
                    implementation_guidance="Reduce total bytes: optimize images, remove unused CSS/JS, and lazy-load non-critical resources.",
                    google_doc_url="https://web.dev/articles/optimize-lcp",
                    tech_stack_guidance={"manual": "Audit the largest resources in the waterfall and eliminate/defer/compress them."},
                )
            )

        if render_blocking:
            urls, _ = dedup_cap([p[0] for p in render_blocking])
            issues.append(
                Issue(
                    rule_id="perf.render_blocking_resources",
                    category=self.plugin_id,
                    title=f"Many render-blocking resources on {len(urls)} page(s)",
                    description=(
                        "Pages loaded a high number of non-cached CSS/JS resources that can block first render. "
                        "This is a heuristic based on the network trace, not a precise critical-path analysis."
                    ),
                    evidence=[
                        Evidence(description=f"{n} blocking CSS/JS resources at {u}", raw_data={"count": n}, source_url=u)
                        for u, n in sorted(render_blocking, key=lambda t: -t[1])[:12]
                    ],
                    affected_urls=urls,
                    severity=Severity.LOW,
                    business_impact="Render-blocking resources delay the first meaningful paint, making pages feel slow.",
                    seo_impact="Delayed rendering worsens FCP/LCP page-speed signals.",
                    confidence_score=0.6,
                    implementation_guidance="Inline critical CSS, defer/async non-critical JS, and remove unused stylesheets.",
                    google_doc_url="https://web.dev/articles/render-blocking-resources",
                    tech_stack_guidance={"manual": "Add defer/async to scripts, split critical vs non-critical CSS, and preload key resources."},
                )
            )

        return issues
