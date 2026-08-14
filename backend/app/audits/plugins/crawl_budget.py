"""Crawl-budget audit.

Deterministic signals from the crawl that waste search engines' crawl budget:
error pages, long redirect chains, very deep pages, orphaned/low-value URLs,
and parameterized URL duplication. All observable from crawl data.
"""

from __future__ import annotations

from urllib.parse import urlparse

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.audits.common import dedup_cap, page_url
from app.core.enums import Severity

DEEP_THRESHOLD = 5
CRAWL_DOC = "https://developers.google.com/search/docs/crawling-indexing/large-site-managing-crawl-budget"


@register_plugin
class CrawlBudgetPlugin(AuditPlugin):
    plugin_id = "crawl_budget"
    display_name = "Crawl Budget"

    def run(self, context: ScanContext) -> list[Issue]:
        issues: list[Issue] = []
        error_pages: list[tuple[str, int]] = []
        long_redirects: list[tuple[str, int]] = []
        deep_pages: list[tuple[str, int]] = []
        param_urls: list[str] = []

        for page in context.pages:
            url = page_url(page)
            status = page.get("status_code")
            if status is not None and status >= 400:
                error_pages.append((url, status))
            chain = page.get("redirect_chain") or []
            if len(chain) > 2:
                long_redirects.append((url, len(chain)))
            depth = int(page.get("depth", 0) or 0)
            if depth > DEEP_THRESHOLD:
                deep_pages.append((url, depth))
            if urlparse(url).query:
                param_urls.append(url)

        if error_pages:
            urls, _ = dedup_cap([u for u, _ in error_pages])
            issues.append(
                Issue(
                    rule_id="crawl.error_pages",
                    category=self.plugin_id,
                    title=f"{len(urls)} error page(s) consuming crawl budget",
                    description="Pages returning 4xx/5xx waste crawl budget and signal poor site health.",
                    evidence=[Evidence(description=f"HTTP {code}: {u}", raw_data={"status": code}, source_url=u) for u, code in error_pages[:15]],
                    affected_urls=urls,
                    severity=Severity.MEDIUM,
                    business_impact="Broken URLs frustrate users and waste the limited attention search engines give your site.",
                    seo_impact="Crawlers spend budget on dead URLs instead of valuable pages, slowing indexing of real content.",
                    confidence_score=1.0,
                    implementation_guidance="Fix or 301-redirect broken URLs, remove internal links to them, and return 410 for permanently gone pages.",
                    google_doc_url=CRAWL_DOC,
                    tech_stack_guidance={"manual": "Resolve each 4xx/5xx: restore, redirect, or return 410; then remove inbound internal links."},
                )
            )

        if long_redirects:
            urls, _ = dedup_cap([u for u, _ in long_redirects])
            issues.append(
                Issue(
                    rule_id="crawl.long_redirect_chains",
                    category=self.plugin_id,
                    title=f"Long redirect chains on {len(urls)} URL(s)",
                    description="Redirect chains longer than 2 hops waste crawl budget and slow users.",
                    evidence=[Evidence(description=f"{hops} hops to reach {u}", raw_data={"hops": hops}, source_url=u) for u, hops in long_redirects[:15]],
                    affected_urls=urls,
                    severity=Severity.LOW,
                    business_impact="Each redirect adds latency; long chains slow page loads and can lose referral data.",
                    seo_impact="Google may stop following long chains, and link equity can dissipate across hops.",
                    confidence_score=1.0,
                    implementation_guidance="Collapse redirect chains to a single hop from the original URL to the final destination.",
                    google_doc_url=CRAWL_DOC,
                    tech_stack_guidance={"manual": "Update redirect rules so each source points directly to the final URL."},
                )
            )

        if deep_pages:
            urls, _ = dedup_cap([u for u, _ in deep_pages])
            issues.append(
                Issue(
                    rule_id="crawl.excessive_depth",
                    category=self.plugin_id,
                    title=f"{len(urls)} page(s) buried deeper than {DEEP_THRESHOLD} clicks",
                    description="Pages far from the homepage are crawled less often and pass less internal link equity.",
                    evidence=[Evidence(description=f"Depth {d}: {u}", raw_data={"depth": d}, source_url=u) for u, d in deep_pages[:15]],
                    affected_urls=urls,
                    severity=Severity.LOW,
                    business_impact="Deep pages are hard for users and crawlers to reach, reducing their traffic potential.",
                    seo_impact="Greater click depth correlates with slower/rarer crawling and weaker ranking of those pages.",
                    confidence_score=0.85,
                    implementation_guidance="Flatten the architecture: add internal links, hub pages, or improved navigation to surface deep content.",
                    google_doc_url=CRAWL_DOC,
                    tech_stack_guidance={"manual": "Link important deep pages from higher-level hub/category pages and the main nav."},
                )
            )

        if len(param_urls) >= 10:
            urls, _ = dedup_cap(param_urls)
            issues.append(
                Issue(
                    rule_id="crawl.parameter_urls",
                    category=self.plugin_id,
                    title=f"{len(urls)} parameterized URL(s) may duplicate crawl paths",
                    description=(
                        "Many URLs with query parameters were crawled. If they serve duplicate/near-duplicate content, "
                        "they can multiply crawl paths. This is a heuristic — confirm which parameters change content."
                    ),
                    evidence=[Evidence(description=f"Parameterized URL: {u}", source_url=u) for u in urls[:15]],
                    affected_urls=urls,
                    severity=Severity.LOW,
                    business_impact="Duplicate parameter URLs dilute crawl efficiency and can split ranking signals.",
                    seo_impact="Faceted/parameter URLs can create crawl traps and duplicate content if not canonicalized.",
                    confidence_score=0.5,
                    implementation_guidance="Canonicalize parameter URLs to the clean version, and disallow crawl-trap parameters in robots.txt where appropriate.",
                    google_doc_url=CRAWL_DOC,
                    tech_stack_guidance={"manual": "Add rel=canonical to the clean URL and control parameter crawling via robots.txt/canonicals."},
                )
            )

        return issues
