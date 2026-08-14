"""Internal Linking audit plugin.

Checks built directly on the link-graph metrics the crawler already
computes per page (`is_orphan`, `in_degree`, `out_degree`, `depth`,
`internal_links`): orphan pages, excessive click depth, broken internal
links (cross-referenced against crawled status codes), generic anchor text
distribution, and weak internal linking (low in-degree relative to the
site's own distribution).
"""

from __future__ import annotations

import statistics

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.core.enums import Severity

_MAX_AFFECTED_URLS = 200
_DEPTH_THRESHOLD = 4

_GENERIC_ANCHOR_PHRASES = {
    "click here",
    "read more",
    "learn more",
    "here",
    "more",
    "this page",
    "link",
    "this link",
    "more info",
    "more information",
    "continue reading",
    "see more",
    "details",
}

_MANUAL_GUIDANCE = {
    "manual": (
        "Add or adjust internal links directly in page templates/content, or update the "
        "site's navigation/sitemap structure to change how pages link to each other."
    )
}


@register_plugin
class InternalLinkingAuditPlugin(AuditPlugin):
    plugin_id = "internal_linking"
    display_name = "Internal Linking"

    def run(self, context: ScanContext) -> list[Issue]:
        pages = context.pages or []
        issues: list[Issue] = []

        issues.extend(self._check_orphan_pages(pages))
        issues.extend(self._check_click_depth(pages))
        issues.extend(self._check_broken_internal_links(pages))
        issues.extend(self._check_generic_anchor_distribution(pages))
        issues.extend(self._check_weak_internal_linking(pages))

        return issues

    # -- orphan pages ------------------------------------------------------

    def _check_orphan_pages(self, pages: list[dict]) -> list[Issue]:
        offenders = [p for p in pages if p.get("is_orphan") and p.get("in_degree", 0) == 0]
        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=f"{p.get('url')} has in_degree=0 (no internal links point to it) and is flagged as an orphan page.",
                raw_data={"in_degree": p.get("in_degree"), "discovered_via": p.get("discovered_via")},
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="internal_linking.orphan_pages",
                category="Internal Linking",
                title="Orphan pages with zero internal inbound links",
                description=f"{len(offenders)} page(s) have no internal links pointing to them from anywhere else in the crawl.",
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.MEDIUM,
                business_impact="These pages are unreachable through normal site navigation, so most visitors will never find them organically.",
                seo_impact="Pages with zero internal inbound links receive no internal link equity and are deprioritized for crawling and ranking.",
                confidence_score=1.0,
                implementation_guidance="Add at least one contextual internal link to each orphan page from a relevant, already-linked page (navigation, related content, or body copy).",
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/crawling-new-content",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- click depth ----------------------------------------------------------

    def _check_click_depth(self, pages: list[dict]) -> list[Issue]:
        offenders = [p for p in pages if isinstance(p.get("depth"), int) and p.get("depth", 0) > _DEPTH_THRESHOLD]
        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=f"{p.get('url')} is {p.get('depth')} clicks deep from the homepage.",
                raw_data={"depth": p.get("depth")},
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="internal_linking.excessive_click_depth",
                category="Internal Linking",
                title=f"Pages buried more than {_DEPTH_THRESHOLD} clicks from the homepage",
                description=f"{len(offenders)} page(s) require more than {_DEPTH_THRESHOLD} clicks to reach from the homepage via the internal link graph.",
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.MEDIUM,
                business_impact="Content buried this deep is unlikely to be found through normal browsing, reducing its traffic and conversion potential.",
                seo_impact="Search engines generally treat click depth as a proxy for a page's importance; deeply buried pages are crawled less frequently and treated as lower priority.",
                confidence_score=0.9,
                implementation_guidance="Flatten the site's navigation/internal linking so important pages are reachable within 3-4 clicks of the homepage, e.g. via hub/category pages, breadcrumbs, or related-content links.",
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/crawling-new-content",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- broken internal links -------------------------------------------------

    def _check_broken_internal_links(self, pages: list[dict]) -> list[Issue]:
        status_by_url: dict[str, int | None] = {}
        for p in pages:
            if p.get("url"):
                status_by_url[p["url"]] = p.get("status_code")
            if p.get("final_url"):
                status_by_url.setdefault(p["final_url"], p.get("status_code"))

        broken_by_source: list[tuple[dict, list[dict]]] = []
        total_broken_links = 0
        for p in pages:
            links = p.get("internal_links") or []
            broken = [
                link for link in links
                if link.get("href") in status_by_url
                and isinstance(status_by_url[link["href"]], int)
                and status_by_url[link["href"]] >= 400
            ]
            if broken:
                broken_by_source.append((p, broken))
                total_broken_links += len(broken)

        if not broken_by_source:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p, _ in broken_by_source])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')} contains {len(broken)} internal link(s) pointing to pages "
                    f"that return an error status, e.g. {broken[0].get('href')} "
                    f"(HTTP {status_by_url.get(broken[0].get('href'))})."
                ),
                raw_data={
                    "broken_targets": [
                        {"href": link.get("href"), "status_code": status_by_url.get(link.get("href"))}
                        for link in broken[:10]
                    ]
                },
                source_url=p.get("url"),
            )
            for p, broken in broken_by_source[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(broken_by_source)))

        return [
            Issue(
                rule_id="internal_linking.broken_internal_links",
                category="Internal Linking",
                title="Internal links pointing to broken pages",
                description=(
                    f"{total_broken_links} internal link(s) across {len(broken_by_source)} "
                    "page(s) point to other crawled pages that returned a 4xx/5xx status code."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.HIGH,
                business_impact="Visitors clicking these links hit an error page, creating a dead-end that damages trust and increases bounce rate.",
                seo_impact="Broken internal links waste crawl budget and internal link equity, and a high volume of them is a site-quality signal search engines can pick up on.",
                confidence_score=1.0,
                implementation_guidance="Update each broken link to point to the correct live URL, or remove the link if the target page is intentionally gone.",
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/links-crawlable",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- anchor text distribution -------------------------------------------

    def _check_generic_anchor_distribution(self, pages: list[dict]) -> list[Issue]:
        total_links = 0
        generic_links = 0
        example_hrefs: list[str] = []

        for p in pages:
            for link in p.get("internal_links") or []:
                total_links += 1
                anchor = (link.get("anchor_text") or "").strip().lower()
                if anchor in _GENERIC_ANCHOR_PHRASES:
                    generic_links += 1
                    if len(example_hrefs) < 10:
                        example_hrefs.append(link.get("href", ""))

        if total_links == 0 or generic_links == 0:
            return []

        ratio = generic_links / total_links
        if ratio < 0.15:
            return []

        evidence = [
            Evidence(
                description=(
                    f"{generic_links} of {total_links} internal links site-wide "
                    f"({ratio:.0%}) use generic anchor text (e.g. \"click here\", \"read more\")."
                ),
                raw_data={"example_targets": example_hrefs},
            )
        ]

        affected_urls, truncated = _dedup_urls(
            [p.get("url", "") for p in pages if any(
                (link.get("anchor_text") or "").strip().lower() in _GENERIC_ANCHOR_PHRASES
                for link in (p.get("internal_links") or [])
            )]
        )
        if truncated:
            evidence.append(_truncation_note(len(affected_urls)))

        return [
            Issue(
                rule_id="internal_linking.generic_anchor_distribution",
                category="Internal Linking",
                title="High proportion of generic anchor text site-wide (heuristic)",
                description=(
                    f"Roughly {ratio:.0%} of internal links across the crawled site use generic, "
                    "non-descriptive anchor text. This is a heuristic aggregate based on matching "
                    "a fixed list of common generic phrases and may undercount other vague "
                    "anchor patterns not on that list."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.LOW,
                business_impact="Visitors and assistive-technology users scanning links site-wide get little indication of what most linked pages contain.",
                seo_impact="Anchor text is a meaningful relevance signal for the linked page's topic; a high proportion of generic anchors site-wide dilutes that signal across the whole internal link graph.",
                confidence_score=0.5,
                implementation_guidance="Establish a content/style guideline requiring descriptive, keyword-relevant anchor text for internal links, and prioritize rewriting the highest-traffic templates first.",
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/links-crawlable",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- weak internal linking -------------------------------------------------

    def _check_weak_internal_linking(self, pages: list[dict]) -> list[Issue]:
        indexable_pages = [
            p for p in pages
            if p.get("status_code") == 200 and not p.get("is_orphan")
        ]
        in_degrees = [p.get("in_degree", 0) for p in indexable_pages if isinstance(p.get("in_degree"), int)]
        if len(in_degrees) < 5:
            # Not enough pages for a meaningful site-wide distribution.
            return []

        median_in_degree = statistics.median(in_degrees)
        if median_in_degree == 0:
            return []

        # "Unusually low" relative to the site's own distribution: fewer than
        # a quarter of the median, and still a small absolute number so this
        # doesn't just flag every page on a site with a naturally low median.
        threshold = max(1, median_in_degree * 0.25)
        offenders = [
            p for p in indexable_pages
            if isinstance(p.get("in_degree"), int) and 0 < p.get("in_degree", 0) < threshold
        ]

        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')} has in_degree={p.get('in_degree')}, well below the "
                    f"site's median in-degree of {median_in_degree:.1f} across {len(in_degrees)} pages."
                ),
                raw_data={"in_degree": p.get("in_degree"), "site_median_in_degree": median_in_degree},
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="internal_linking.weak_internal_linking",
                category="Internal Linking",
                title="Pages with unusually low internal inbound links (heuristic)",
                description=(
                    f"{len(offenders)} indexable page(s) have far fewer internal inbound links "
                    f"than the site's typical page (median in-degree {median_in_degree:.1f}). "
                    "This is a heuristic, relative comparison against this site's own "
                    "distribution, not an absolute threshold."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.LOW,
                business_impact="These pages are harder for visitors to discover through normal site browsing compared to the rest of the site.",
                seo_impact="Lower relative in-degree means less internal link equity flowing to these pages, which can put them at a ranking disadvantage compared to better-linked pages on the same site.",
                confidence_score=0.55,
                implementation_guidance="Add internal links to these pages from higher-traffic or higher-authority pages on the site (navigation, related-content modules, contextual body links).",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]


def _dedup_urls(urls: list[str]) -> tuple[list[str], bool]:
    seen: list[str] = []
    for u in urls:
        if u and u not in seen:
            seen.append(u)
    truncated = len(seen) > _MAX_AFFECTED_URLS
    return seen[:_MAX_AFFECTED_URLS], truncated


def _truncation_note(total: int) -> Evidence:
    return Evidence(
        description=(
            f"{total} total affected items were found; the list has been truncated to the "
            f"first {_MAX_AFFECTED_URLS} for readability."
        )
    )
