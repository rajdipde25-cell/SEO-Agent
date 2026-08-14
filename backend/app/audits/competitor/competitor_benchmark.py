"""Competitor benchmarking.

Compares the audited site's homepage against each competitor URL on a set of
OBSERVABLE surface signals (HTTPS, title/meta presence, structured-data
presence, word count, response time). Deliberately scoped and labeled as a
homepage-level surface comparison — NOT a full audit of the competitor (we
don't crawl their whole site). Only runs when competitor_urls are provided.

Network fetch uses a short-timeout sync httpx call; the orchestrator runs
plugins in a worker thread, so blocking I/O here is acceptable.
"""

from __future__ import annotations

import logging
import re

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.audits.common import page_url
from app.core.enums import Severity

logger = logging.getLogger(__name__)

_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
_META_DESC_RE = re.compile(
    r"<meta[^>]+name=[\"']description[\"'][^>]+content=[\"']([^\"']*)[\"']", re.IGNORECASE
)


def _surface_signals_from_html(url: str, html: str, elapsed_ms: int | None) -> dict:
    has_title = bool(_TITLE_RE.search(html))
    has_meta = bool(_META_DESC_RE.search(html))
    has_schema = "application/ld+json" in html.lower()
    text = re.sub(r"<[^>]+>", " ", html)
    word_count = len(re.sub(r"\s+", " ", text).split())
    return {
        "url": url,
        "https": url.lower().startswith("https://"),
        "has_title": has_title,
        "has_meta_description": has_meta,
        "has_structured_data": has_schema,
        "word_count": word_count,
        "response_time_ms": elapsed_ms,
    }


def _fetch_competitor(url: str) -> dict | None:
    try:
        import httpx

        with httpx.Client(timeout=15.0, follow_redirects=True, headers={"User-Agent": "WIP-CompetitorBench/1.0"}) as client:
            resp = client.get(url)
            elapsed = int(resp.elapsed.total_seconds() * 1000) if resp.elapsed else None
            if resp.status_code >= 400:
                return {"url": url, "error": f"HTTP {resp.status_code}"}
            return _surface_signals_from_html(str(resp.url), resp.text, elapsed)
    except Exception as exc:
        logger.warning("Competitor fetch failed for %s: %s", url, exc)
        return {"url": url, "error": str(exc)}


@register_plugin
class CompetitorBenchmarkPlugin(AuditPlugin):
    plugin_id = "competitor_benchmark"
    display_name = "Competitor Benchmarking"

    def run(self, context: ScanContext) -> list[Issue]:
        if not context.competitor_urls:
            return []

        # Our homepage signals (from the crawl we already did).
        home = None
        for page in context.pages:
            if page_url(page).rstrip("/") == context.root_url.rstrip("/"):
                home = page
                break
        home = home or (context.pages[0] if context.pages else None)
        if home is None:
            return []

        ours = {
            "https": context.root_url.lower().startswith("https://"),
            "has_title": bool(home.get("title")),
            "has_meta_description": bool(home.get("meta_description")),
            "has_structured_data": bool(home.get("structured_data")),
            "word_count": home.get("word_count") or 0,
            "response_time_ms": home.get("response_time_ms"),
        }

        competitors = [c for c in (_fetch_competitor(u) for u in context.competitor_urls) if c]
        valid = [c for c in competitors if "error" not in c]
        if not valid:
            return []

        issues: list[Issue] = []
        # Structured data gap
        comp_with_schema = [c["url"] for c in valid if c.get("has_structured_data")]
        if not ours["has_structured_data"] and comp_with_schema:
            issues.append(
                Issue(
                    rule_id="competitor.structured_data_gap",
                    category=self.plugin_id,
                    title="Competitors use structured data on their homepage; you don't",
                    description=(
                        "A homepage-level surface comparison found competitor homepages emitting JSON-LD structured "
                        "data while yours does not. This compares homepages only, not full sites."
                    ),
                    evidence=[Evidence(description=f"Competitor with structured data: {u}", source_url=u) for u in comp_with_schema],
                    affected_urls=[context.root_url],
                    severity=Severity.LOW,
                    business_impact="Competitors may earn richer, more clickable search listings than you on comparable queries.",
                    seo_impact="Structured data can unlock rich results your competitors get and you miss.",
                    confidence_score=0.7,
                    implementation_guidance="Add relevant JSON-LD (Organization, and content-type-specific schema) to your homepage and key templates.",
                    google_doc_url="https://developers.google.com/search/docs/appearance/structured-data/search-gallery",
                    tech_stack_guidance={"manual": "Add JSON-LD matching your business/content types; validate with the Rich Results Test."},
                )
            )

        # Content depth gap
        comp_words = [c["word_count"] for c in valid if c.get("word_count")]
        if comp_words:
            avg_comp = sum(comp_words) / len(comp_words)
            if ours["word_count"] and avg_comp > ours["word_count"] * 1.8:
                issues.append(
                    Issue(
                        rule_id="competitor.content_depth_gap",
                        category=self.plugin_id,
                        title="Competitor homepages have substantially more content",
                        description=(
                            f"Your homepage has ~{ours['word_count']} words vs competitors' ~{avg_comp:.0f} average. "
                            "Word count is a rough proxy for content depth, compared at the homepage level only."
                        ),
                        evidence=[Evidence(description=f"{c['word_count']} words: {c['url']}", raw_data={"word_count": c["word_count"]}, source_url=c["url"]) for c in valid if c.get("word_count")][:6],
                        affected_urls=[context.root_url],
                        severity=Severity.INFO,
                        business_impact="Thinner homepage content may communicate less value and fewer entry points than competitors.",
                        seo_impact="More comprehensive content can target more queries — though depth matters more than raw word count.",
                        confidence_score=0.45,
                        implementation_guidance="Evaluate whether your homepage clearly communicates value and covers key topics; expand where thin, but prioritize quality over word count.",
                        google_doc_url=None,
                        tech_stack_guidance={"manual": "Review competitor homepages for sections/topics you lack and add genuinely useful content."},
                    )
                )

        # HTTPS gap (rare but observable)
        if not ours["https"] and any(c.get("https") for c in valid):
            issues.append(
                Issue(
                    rule_id="competitor.https_gap",
                    category=self.plugin_id,
                    title="Competitors serve HTTPS; your site does not",
                    description="Competitor homepages use HTTPS while the audited site was reached over HTTP.",
                    evidence=[Evidence(description=f"HTTPS competitor: {c['url']}", source_url=c["url"]) for c in valid if c.get("https")][:5],
                    affected_urls=[context.root_url],
                    severity=Severity.MEDIUM,
                    business_impact="Lacking HTTPS while competitors have it is a visible trust and security disadvantage.",
                    seo_impact="HTTPS is a baseline expectation and a lightweight ranking signal your competitors already meet.",
                    confidence_score=0.9,
                    implementation_guidance="Migrate fully to HTTPS with a valid certificate and HTTP-to-HTTPS redirects.",
                    google_doc_url="https://developers.google.com/search/docs/crawling-indexing/https",
                    tech_stack_guidance={"manual": "Install TLS, force HTTPS sitewide, and redirect all HTTP traffic."},
                )
            )

        return issues
