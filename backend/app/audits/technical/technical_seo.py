"""Technical SEO audit plugin.

Deterministic, crawl-graph-and-status-code-level checks: redirect chains/
loops, 4xx/5xx responses, canonical tag correctness, duplicate canonical
targets (index bloat), orphan pages, and sitemap-vs-status-code waste.

Two checks called out in the spec are intentionally NOT implemented here,
rather than faked:

- robots.txt content validation: `ScanContext`/`PageRecord` do not carry the
  fetched robots.txt body or parsed directives anywhere the plugin can see
  (the crawler's `robots.fetch_robots_policy` result is consumed internally
  by the crawler to decide what to fetch, but is not threaded through onto
  `PageRecord` or `ScanContext.config`). Fabricating a robots.txt fetch here
  would duplicate crawl-time network I/O out-of-band and risk a plugin
  reporting on a fetch that used different conditions (UA, timing) than the
  one that actually gated the crawl. Skipped cleanly.
- hreflang validation: `PageRecord` has no extracted `hreflang` field (only
  `structured_data`, which is JSON-LD/microdata/RDFa, not `<link
  rel="alternate" hreflang>` tags). Guessing at hreflang values by scanning
  `structured_data` would be exactly the kind of fabricated finding this
  plugin must not produce. Skipped cleanly.
"""

from __future__ import annotations

from collections import defaultdict
from urllib.parse import urlparse

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.core.enums import Severity, TechStack

_MAX_AFFECTED_URLS = 200

_MANUAL_GUIDANCE = {
    "manual": (
        "Open the affected URL(s) directly, inspect the HTTP response chain "
        "(e.g. `curl -IL <url>`) and the `<head>` markup, and correct the "
        "redirect target / canonical tag / status code at the server or "
        "page-template level."
    )
}


@register_plugin
class TechnicalSEOAuditPlugin(AuditPlugin):
    plugin_id = "technical_seo"
    display_name = "Technical SEO"

    def run(self, context: ScanContext) -> list[Issue]:
        pages = context.pages or []
        issues: list[Issue] = []

        issues.extend(self._check_redirect_chains(pages))
        issues.extend(self._check_redirect_loops(pages))
        issues.extend(self._check_error_status_codes(pages))
        issues.extend(self._check_canonical_issues(context, pages))
        issues.extend(self._check_duplicate_canonicals(pages))
        issues.extend(self._check_orphan_pages(pages))
        issues.extend(self._check_sitemap_errors(pages))

        return issues

    # -- redirect chains -------------------------------------------------

    def _check_redirect_chains(self, pages: list[dict]) -> list[Issue]:
        offenders = []
        for page in pages:
            chain = page.get("redirect_chain") or []
            if len(chain) > 2:
                offenders.append(page)

        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')} passed through {len(p.get('redirect_chain') or [])} "
                    "redirect hops before reaching its final destination."
                ),
                snippet=" -> ".join((p.get("redirect_chain") or [])),
                raw_data={"redirect_chain": p.get("redirect_chain"), "final_url": p.get("final_url")},
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="technical_seo.redirect_chain_too_long",
                category="Technical SEO",
                title="Redirect chains longer than 2 hops",
                description=(
                    f"{len(offenders)} URL(s) require more than 2 redirect hops to reach "
                    "their final destination. Each hop adds latency and dilutes link equity, "
                    "and Google's crawler may not follow arbitrarily long chains."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.MEDIUM,
                business_impact=(
                    "Visitors following links or bookmarks to these URLs experience extra "
                    "load-time latency per hop, and some will bounce before the final page loads."
                ),
                seo_impact=(
                    "Long redirect chains slow crawl efficiency and can cause Googlebot to stop "
                    "following the chain before reaching the final URL, so link equity and "
                    "indexing signals may not fully pass through."
                ),
                confidence_score=1.0,
                implementation_guidance=(
                    "Update internal links and server redirect rules to point directly at the "
                    "final destination URL in a single 301 hop, eliminating the intermediate steps."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/301-redirects",
                tech_stack_guidance={
                    **_MANUAL_GUIDANCE,
                    "nextjs": "Consolidate chained entries in next.config.js `redirects()` into a single direct redirect.",
                    "wordpress": "Check Yoast/RankMath redirect manager and any redirect plugins (e.g. Redirection) for chained rules and collapse them into one.",
                    "shopify": "Check Settings > Apps and sales channels > ... or the URL Redirects admin page for chained redirects and collapse them into one.",
                },
            )
        ]

    def _check_redirect_loops(self, pages: list[dict]) -> list[Issue]:
        offenders = []
        for page in pages:
            chain = page.get("redirect_chain") or []
            if not chain:
                continue
            final_url = page.get("final_url") or page.get("url")
            all_hops = list(chain) + ([final_url] if final_url else [])
            if len(all_hops) != len(set(all_hops)):
                offenders.append(page)

        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=f"{p.get('url')} redirects back to a URL already visited in its own chain.",
                snippet=" -> ".join(([p.get("url")] if p.get("url") else []) + (p.get("redirect_chain") or [])),
                raw_data={"redirect_chain": p.get("redirect_chain")},
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="technical_seo.redirect_loop",
                category="Technical SEO",
                title="Redirect loop detected",
                description=(
                    f"{len(offenders)} URL(s) are part of a redirect loop, where the chain "
                    "revisits a URL it already passed through."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.CRITICAL,
                business_impact=(
                    "Any visitor or search engine following this URL will never reach a real "
                    "page — their browser will show a 'too many redirects' error."
                ),
                seo_impact=(
                    "Googlebot cannot index a page stuck in a redirect loop; the URL and any "
                    "link equity pointing to it are effectively wasted."
                ),
                confidence_score=1.0,
                implementation_guidance=(
                    "Trace the redirect rule chain (server config, CMS redirect plugin, or "
                    "framework routing) and remove the rule that sends traffic back to an "
                    "earlier URL in the chain."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/301-redirects",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- status codes ------------------------------------------------------

    def _check_error_status_codes(self, pages: list[dict]) -> list[Issue]:
        client_errors = [p for p in pages if _status_class(p.get("status_code")) == 4]
        server_errors = [p for p in pages if _status_class(p.get("status_code")) == 5]

        issues: list[Issue] = []
        if client_errors:
            issues.append(self._status_code_issue(client_errors, is_server_error=False))
        if server_errors:
            issues.append(self._status_code_issue(server_errors, is_server_error=True))
        return issues

    def _status_code_issue(self, offenders: list[dict], *, is_server_error: bool) -> Issue:
        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=f"{p.get('url')} returned HTTP {p.get('status_code')}.",
                raw_data={"status_code": p.get("status_code"), "discovered_via": p.get("discovered_via")},
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        kind = "server error (5xx)" if is_server_error else "client error (4xx)"
        return Issue(
            rule_id=f"technical_seo.{'5xx' if is_server_error else '4xx'}_status_codes",
            category="Technical SEO",
            title=f"Crawled pages returning {kind} status codes",
            description=(
                f"{len(offenders)} crawled URL(s) returned a {kind} HTTP status code "
                "instead of a successful response."
            ),
            evidence=evidence,
            affected_urls=affected_urls,
            severity=Severity.CRITICAL if is_server_error else Severity.HIGH,
            business_impact=(
                "Visitors reaching these URLs (from search results, backlinks, or internal "
                "navigation) hit an error page instead of content, directly costing conversions."
            ),
            seo_impact=(
                "Googlebot treats these as broken pages: they will be dropped from the index "
                "or never indexed, and any internal/external links pointing at them waste "
                "crawl budget and link equity."
            ),
            confidence_score=1.0,
            implementation_guidance=(
                "For each affected URL, determine whether the page should exist: restore the "
                "content and fix the underlying server/application error, or if the page is "
                "intentionally gone, issue a proper 301 redirect to its replacement or a 410 "
                "if there is no replacement."
            ),
            google_doc_url="https://developers.google.com/search/docs/crawling-indexing/http-network-errors",
            tech_stack_guidance=_MANUAL_GUIDANCE,
        )

    # -- canonical tags ------------------------------------------------------

    def _check_canonical_issues(self, context: ScanContext, pages: list[dict]) -> list[Issue]:
        issues: list[Issue] = []
        root_domain = urlparse(context.root_url).netloc.lower()

        missing = [
            p for p in pages
            if _status_class(p.get("status_code")) == 2 and not (p.get("canonical") or "").strip()
        ]
        if missing:
            affected_urls, truncated = _dedup_urls([p.get("url", "") for p in missing])
            evidence = [
                Evidence(
                    description=f"{p.get('url')} has no <link rel=\"canonical\"> tag.",
                    source_url=p.get("url"),
                )
                for p in missing[:20]
            ]
            if truncated:
                evidence.append(_truncation_note(len(missing)))
            issues.append(
                Issue(
                    rule_id="technical_seo.canonical_missing",
                    category="Technical SEO",
                    title="Pages missing a canonical tag",
                    description=(
                        f"{len(missing)} successfully-crawled page(s) do not declare a "
                        "canonical URL."
                    ),
                    evidence=evidence,
                    affected_urls=affected_urls,
                    severity=Severity.MEDIUM,
                    business_impact=(
                        "Without an explicit canonical, search engines choose which URL "
                        "variant represents the page, which can dilute the ranking signal "
                        "for pages reachable via multiple URL parameters or paths."
                    ),
                    seo_impact=(
                        "Missing canonical tags increase the risk of duplicate-content "
                        "signals being split across near-identical URLs instead of "
                        "consolidating on one indexable version."
                    ),
                    confidence_score=1.0,
                    implementation_guidance=(
                        "Add a self-referencing <link rel=\"canonical\" href=\"...\"> tag to "
                        "the page <head> pointing at the preferred absolute URL."
                    ),
                    google_doc_url="https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls",
                    tech_stack_guidance={
                        **_MANUAL_GUIDANCE,
                        "nextjs": "Set the canonical via `alternates.canonical` in `generateMetadata()` or `next/head`.",
                        "react": "Add a <link rel=\"canonical\"> tag via react-helmet (or equivalent) in the page component.",
                        "wordpress": "Edit via Yoast/RankMath SEO plugin's canonical URL field on the page/post.",
                        "shopify": "Shopify sets canonicals automatically on most templates; for custom templates add the tag in theme.liquid's <head>.",
                        "webflow": "Use Webflow's Page Settings SEO panel canonical URL field.",
                    },
                )
            )

        cross_domain = [
            p for p in pages
            if (p.get("canonical") or "").strip()
            and urlparse(p["canonical"]).netloc.lower()
            and urlparse(p["canonical"]).netloc.lower() != root_domain
        ]
        if cross_domain:
            affected_urls, truncated = _dedup_urls([p.get("url", "") for p in cross_domain])
            evidence = [
                Evidence(
                    description=f"{p.get('url')} has a canonical tag pointing to a different domain: {p.get('canonical')}.",
                    raw_data={"canonical": p.get("canonical")},
                    source_url=p.get("url"),
                )
                for p in cross_domain[:20]
            ]
            if truncated:
                evidence.append(_truncation_note(len(cross_domain)))
            issues.append(
                Issue(
                    rule_id="technical_seo.canonical_cross_domain",
                    category="Technical SEO",
                    title="Canonical tag points to a different domain",
                    description=(
                        f"{len(cross_domain)} page(s) declare a canonical URL on a different "
                        f"domain than the site being audited ({root_domain})."
                    ),
                    evidence=evidence,
                    affected_urls=affected_urls,
                    severity=Severity.HIGH,
                    business_impact=(
                        "Search engines may consolidate ranking signals onto the external "
                        "domain instead of this site, effectively donating the page's "
                        "authority away."
                    ),
                    seo_impact=(
                        "A cross-domain canonical tells Google this exact page is a "
                        "duplicate of a page on another site, which can remove this page "
                        "from this site's index entirely."
                    ),
                    confidence_score=1.0,
                    implementation_guidance=(
                        "Verify whether the cross-domain canonical is intentional (e.g. "
                        "syndicated content). If not, correct the canonical tag to a "
                        "self-referencing or same-domain absolute URL."
                    ),
                    google_doc_url="https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls",
                    tech_stack_guidance=_MANUAL_GUIDANCE,
                )
            )

        return issues

    def _check_duplicate_canonicals(self, pages: list[dict]) -> list[Issue]:
        by_target: dict[str, list[dict]] = defaultdict(list)
        for p in pages:
            canonical = (p.get("canonical") or "").strip()
            url = (p.get("url") or "").strip()
            if canonical and url and canonical != url:
                by_target[canonical].append(p)

        offending_targets = {target: group for target, group in by_target.items() if len(group) >= 3}
        if not offending_targets:
            return []

        all_source_urls = [p.get("url", "") for group in offending_targets.values() for p in group]
        affected_urls, truncated = _dedup_urls(all_source_urls)

        evidence = []
        for target, group in list(offending_targets.items())[:10]:
            evidence.append(
                Evidence(
                    description=(
                        f"{len(group)} distinct URLs all declare canonical -> {target}: "
                        + ", ".join(p.get("url", "") for p in group[:5])
                        + ("..." if len(group) > 5 else "")
                    ),
                    raw_data={"canonical_target": target, "source_urls": [p.get("url") for p in group]},
                )
            )
        if truncated or len(offending_targets) > 10:
            evidence.append(_truncation_note(len(all_source_urls)))

        return [
            Issue(
                rule_id="technical_seo.duplicate_canonical_targets",
                category="Technical SEO",
                title="Many distinct URLs canonicalize to the same target",
                description=(
                    f"{len(offending_targets)} canonical target URL(s) each receive 3 or more "
                    "distinct source pages pointing at them, a common index-bloat signal "
                    "(e.g. faceted navigation or parameterized duplicates not being pruned)."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.MEDIUM,
                business_impact=(
                    "Large numbers of near-duplicate URLs waste crawl budget that could "
                    "otherwise go to discovering and refreshing genuinely unique pages."
                ),
                seo_impact=(
                    "A high ratio of duplicate-to-unique URLs is a well-known index bloat "
                    "signal that can dilute site-wide crawl efficiency and quality signals."
                ),
                confidence_score=0.85,
                implementation_guidance=(
                    "Review whether all source URLs canonicalizing to the same target are "
                    "genuinely necessary (e.g. faceted filters). Where they are not intended "
                    "to be independently discoverable, block them via robots.txt or noindex "
                    "instead of relying solely on canonical."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- orphans / sitemap waste ------------------------------------------

    def _check_orphan_pages(self, pages: list[dict]) -> list[Issue]:
        offenders = [p for p in pages if p.get("is_orphan")]
        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')} was discovered via '{p.get('discovered_via')}' "
                    f"(e.g. sitemap) but has in_degree=0 — no crawled page links to it internally."
                ),
                raw_data={"in_degree": p.get("in_degree"), "discovered_via": p.get("discovered_via")},
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="technical_seo.orphan_pages",
                category="Technical SEO",
                title="Orphan pages with no internal links",
                description=(
                    f"{len(offenders)} page(s) exist (found via sitemap or direct discovery) "
                    "but have no internal links pointing to them from anywhere else on the site."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.MEDIUM,
                business_impact=(
                    "Users can only reach these pages via a direct URL or external link — "
                    "they are invisible to anyone browsing the site's own navigation."
                ),
                seo_impact=(
                    "Pages with no internal links receive little to no crawl priority or "
                    "internal link equity, making them far less likely to rank."
                ),
                confidence_score=1.0,
                implementation_guidance=(
                    "Add contextual internal links from relevant existing pages (navigation, "
                    "related-content blocks, or body copy) pointing to each orphan page."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/crawling-new-content",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    def _check_sitemap_errors(self, pages: list[dict]) -> list[Issue]:
        offenders = [
            p for p in pages
            if p.get("in_sitemap") and _status_class(p.get("status_code")) in (4, 5)
        ]
        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')} is listed in the XML sitemap but returned HTTP "
                    f"{p.get('status_code')}."
                ),
                raw_data={"status_code": p.get("status_code")},
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="technical_seo.sitemap_error_urls",
                category="Technical SEO",
                title="Sitemap contains URLs returning errors",
                description=(
                    f"{len(offenders)} URL(s) listed in the XML sitemap return a 4xx/5xx "
                    "status code instead of a successful response."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.HIGH,
                business_impact=(
                    "Search engines treat the sitemap as a trusted list of important pages; "
                    "broken entries waste that trust and the crawl budget spent fetching them."
                ),
                seo_impact=(
                    "A sitemap with a meaningful proportion of error URLs signals poor site "
                    "maintenance to Google and directly wastes crawl budget on dead URLs "
                    "instead of live content."
                ),
                confidence_score=1.0,
                implementation_guidance=(
                    "Remove these URLs from the sitemap if they are intentionally gone, or "
                    "fix the underlying error/redirect so the sitemap only lists live, "
                    "200-status pages."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap",
                tech_stack_guidance={
                    **_MANUAL_GUIDANCE,
                    "nextjs": "Regenerate `sitemap.xml`/`sitemap.ts` output to exclude the broken routes.",
                    "wordpress": "Yoast/RankMath regenerate the sitemap automatically once the underlying page issue is fixed or the page is deleted/redirected — trigger a re-save or cache clear.",
                    "shopify": "Shopify's sitemap.xml is auto-generated from products/collections/pages; unpublish or fix the underlying resource so it drops out.",
                },
            )
        ]


def _status_class(status_code: int | None) -> int | None:
    if status_code is None:
        return None
    return status_code // 100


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
            f"{total} total affected URLs were found; the list has been truncated to the "
            f"first {_MAX_AFFECTED_URLS} for readability."
        )
    )
