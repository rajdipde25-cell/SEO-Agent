"""Google Search Essentials compliance audit plugin.

A checklist mapped directly to Google's published Search Essentials
technical requirements (https://developers.google.com/search/docs/essentials).
Each check that maps 1:1 to a specific Search Essentials/Search Central page
links to that doc; checks without a clean documentation mapping omit
`google_doc_url` rather than guessing at a URL.

Two checks named in the spec are intentionally narrowed or skipped rather
than fabricated:

- Intrusive interstitials: `PageRecord` carries no signal that would let us
  detect an interstitial/pop-up heuristically (no DOM overlay detection, no
  viewport-obstruction measurement from axe/lighthouse data is wired for
  this). Rather than guess from `html_rendered` text length, this check is
  skipped entirely when no signal is available, per the spec's own
  instruction not to fabricate one.
- Cloaking: implemented as a genuinely low-confidence heuristic (see
  `_check_cloaking_risk`) comparing extracted text volume between raw and
  rendered HTML for the same page. This is explicitly NOT a claim that
  cloaking is occurring — many honest JS-rendered sites (SPAs) will show a
  large raw-vs-rendered delta with zero intent to deceive crawlers. Confidence
  is capped at 0.5 and the wording is hedged accordingly.
"""

from __future__ import annotations

from urllib.parse import urlparse

from bs4 import BeautifulSoup

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.core.enums import Severity

_MAX_AFFECTED_URLS = 200
_ESSENTIALS_DOC = "https://developers.google.com/search/docs/essentials"

_MANUAL_GUIDANCE = {
    "manual": (
        "Review the affected URL(s) against the specific Search Essentials requirement "
        "cited and correct the server response, redirect, or markup accordingly."
    )
}


@register_plugin
class SearchEssentialsAuditPlugin(AuditPlugin):
    plugin_id = "search_essentials"
    display_name = "Google Search Essentials Compliance"

    def run(self, context: ScanContext) -> list[Issue]:
        pages = context.pages or []
        issues: list[Issue] = []

        issues.extend(self._check_crawlable(pages))
        issues.extend(self._check_unique_titles(pages))
        issues.extend(self._check_https(context, pages))
        issues.extend(self._check_cloaking_risk(pages))
        # Intrusive interstitials: no reliable signal available in PageRecord
        # (no overlay/viewport-obstruction detection is wired up yet) — skip
        # cleanly rather than fabricate a heuristic with no underlying data.

        return issues

    # -- crawlability --------------------------------------------------------

    def _check_crawlable(self, pages: list[dict]) -> list[Issue]:
        offenders = []
        for p in pages:
            status = p.get("status_code")
            robots_meta = (p.get("robots_meta") or "").lower()
            blocked_by_meta = "noindex" in robots_meta or "none" == robots_meta.strip()
            if status != 200 or blocked_by_meta:
                offenders.append((p, blocked_by_meta))

        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p, _ in offenders])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')} returned HTTP {p.get('status_code')}"
                    + (" and has a robots meta tag containing 'noindex'." if blocked else ".")
                ),
                raw_data={"status_code": p.get("status_code"), "robots_meta": p.get("robots_meta")},
                source_url=p.get("url"),
            )
            for p, blocked in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="search_essentials.not_crawlable_indexable",
                category="Google Search Essentials Compliance",
                title="Pages that are not crawlable/indexable",
                description=(
                    f"{len(offenders)} page(s) either did not return a 200 status code, or "
                    "are explicitly blocked from indexing via a robots meta tag — both violate "
                    "the baseline Search Essentials requirement that Google must be able to "
                    "find and access a page to show it in Search."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.CRITICAL,
                business_impact=(
                    "These pages cannot appear in Google Search results at all while this "
                    "condition holds, regardless of content quality."
                ),
                seo_impact=(
                    "Search Essentials requires that Google can technically access and index "
                    "a page for it to be eligible to rank; a non-200 status or a noindex "
                    "directive removes that eligibility entirely."
                ),
                confidence_score=1.0,
                implementation_guidance=(
                    "For non-200 pages, fix the underlying error or redirect. For pages "
                    "unintentionally marked noindex, remove the noindex directive from the "
                    "robots meta tag or X-Robots-Tag header."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/block-indexing",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- unique titles ------------------------------------------------------

    def _check_unique_titles(self, pages: list[dict]) -> list[Issue]:
        ok_pages = [p for p in pages if p.get("status_code") == 200]
        seen: dict[str, list[dict]] = {}
        for p in ok_pages:
            title = (p.get("title") or "").strip().lower()
            seen.setdefault(title, []).append(p)

        missing = seen.get("", [])
        duplicate_groups = {t: group for t, group in seen.items() if t and len(group) > 1}

        issues: list[Issue] = []
        if missing:
            affected_urls, truncated = _dedup_urls([p.get("url", "") for p in missing])
            evidence = [
                Evidence(description=f"{p.get('url')} has no title tag.", source_url=p.get("url"))
                for p in missing[:20]
            ]
            if truncated:
                evidence.append(_truncation_note(len(missing)))
            issues.append(
                Issue(
                    rule_id="search_essentials.title_missing",
                    category="Google Search Essentials Compliance",
                    title="Pages without a unique title (Search Essentials)",
                    description=f"{len(missing)} page(s) have no title tag at all, failing the Search Essentials guidance that every page should have a unique, descriptive title.",
                    evidence=evidence,
                    affected_urls=affected_urls,
                    severity=Severity.HIGH,
                    business_impact="Search results for these pages show a poor or auto-generated headline, reducing click-through.",
                    seo_impact="Search Essentials specifically calls out unique page titles as a baseline quality signal Google uses to understand and present a page.",
                    confidence_score=1.0,
                    implementation_guidance="Add a unique, descriptive <title> tag to each affected page.",
                    google_doc_url="https://developers.google.com/search/docs/appearance/title-link",
                    tech_stack_guidance=_MANUAL_GUIDANCE,
                )
            )

        if duplicate_groups:
            all_urls = [p.get("url", "") for group in duplicate_groups.values() for p in group]
            affected_urls, truncated = _dedup_urls(all_urls)
            evidence = []
            for title, group in list(duplicate_groups.items())[:10]:
                evidence.append(
                    Evidence(
                        description=f"{len(group)} pages share the title \"{title}\": " + ", ".join(p.get("url", "") for p in group[:5]),
                        raw_data={"title": title, "urls": [p.get("url") for p in group]},
                    )
                )
            if truncated or len(duplicate_groups) > 10:
                evidence.append(_truncation_note(len(all_urls)))
            issues.append(
                Issue(
                    rule_id="search_essentials.title_not_unique",
                    category="Google Search Essentials Compliance",
                    title="Pages without a unique title across the site (Search Essentials)",
                    description=f"{len(duplicate_groups)} title(s) are duplicated across multiple pages, failing the Search Essentials guidance that each page should have a unique title.",
                    evidence=evidence,
                    affected_urls=affected_urls,
                    severity=Severity.MEDIUM,
                    business_impact="Users cannot tell these pages apart in search results before clicking.",
                    seo_impact="Search Essentials recommends unique titles per page so Google (and users) can distinguish each page's specific content.",
                    confidence_score=1.0,
                    implementation_guidance="Give each page a distinct, content-specific title.",
                    google_doc_url="https://developers.google.com/search/docs/appearance/title-link",
                    tech_stack_guidance=_MANUAL_GUIDANCE,
                )
            )

        return issues

    # -- https ---------------------------------------------------------------

    def _check_https(self, context: ScanContext, pages: list[dict]) -> list[Issue]:
        root_scheme = urlparse(context.root_url).scheme.lower()
        offenders = [p for p in pages if urlparse(p.get("url", "")).scheme.lower() == "http"]

        if root_scheme != "https" and not offenders:
            offenders = [{"url": context.root_url}]

        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(description=f"{p.get('url')} is served over plain HTTP, not HTTPS.", source_url=p.get("url"))
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="search_essentials.https_not_used",
                category="Google Search Essentials Compliance",
                title="Pages not served over HTTPS",
                description=f"{len(offenders)} URL(s) are served over HTTP instead of HTTPS.",
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.HIGH,
                business_impact="Browsers flag HTTP pages as 'Not Secure', which erodes visitor trust and can block form submissions on some sites.",
                seo_impact="Search Essentials and Google's ranking systems treat HTTPS as a baseline security expectation; HTTP pages are disadvantaged relative to HTTPS equivalents.",
                confidence_score=1.0,
                implementation_guidance="Obtain/enable a TLS certificate and serve all pages over HTTPS, with HTTP requests 301-redirected to the HTTPS equivalent.",
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/https",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- cloaking heuristic ---------------------------------------------------

    def _check_cloaking_risk(self, pages: list[dict]) -> list[Issue]:
        offenders = []
        for p in pages:
            html_raw = p.get("html_raw") or ""
            html_rendered = p.get("html_rendered")
            if not html_raw or not html_rendered or not p.get("rendered"):
                continue

            raw_text_len = len(_extract_text(html_raw))
            rendered_text_len = len(p.get("text_content") or _extract_text(html_rendered))

            if raw_text_len < 50 and rendered_text_len > 0:
                # Almost no server-rendered text at all (e.g. pure client-side
                # SPA shell) — not comparable, skip to avoid false positives.
                continue

            if raw_text_len > 0 and rendered_text_len > raw_text_len * 5 and rendered_text_len - raw_text_len > 500:
                offenders.append((p, raw_text_len, rendered_text_len))

        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p, _, _ in offenders])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')}: raw HTML text content is ~{raw_len} characters, but "
                    f"rendered (JS-executed) text content is ~{rendered_len} characters — a "
                    f"{round(rendered_len / max(raw_len, 1), 1)}x difference."
                ),
                raw_data={"raw_text_length": raw_len, "rendered_text_length": rendered_len},
                source_url=p.get("url"),
            )
            for p, raw_len, rendered_len in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="search_essentials.cloaking_risk_heuristic",
                category="Google Search Essentials Compliance",
                title="Large raw-vs-rendered content gap may indicate cloaking risk (heuristic)",
                description=(
                    f"{len(offenders)} page(s) show a large gap between the text content "
                    "present in the raw HTML response and the text content present after "
                    "JavaScript rendering. This pattern MAY indicate cloaking (serving "
                    "different content to crawlers vs. users) but is far more commonly "
                    "explained by legitimate client-side-rendered content (SPAs, lazy-loaded "
                    "sections). This is a low-confidence heuristic proxy signal, not a "
                    "verified finding of cloaking, and should be manually reviewed before "
                    "acting on it."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.LOW,
                business_impact=(
                    "If this gap turns out to reflect a genuine cloaking setup, it risks a "
                    "manual action from Google that could remove the site from search results "
                    "entirely; if it is benign client-side rendering, there is likely no "
                    "business impact at all."
                ),
                seo_impact=(
                    "Google's Search Essentials explicitly prohibit cloaking. A confirmed "
                    "instance can lead to manual action and removal from the index — but this "
                    "check alone cannot distinguish cloaking from ordinary JS rendering."
                ),
                confidence_score=0.45,
                implementation_guidance=(
                    "Manually compare what Googlebot would see (e.g. via URL Inspection Tool "
                    "'View Crawled Page') against what real users see in a browser for the "
                    "affected URLs. If content genuinely differs by intent (not just by "
                    "render timing), correct the server response to match rendered content."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/cloaking",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]


def _extract_text(html: str) -> str:
    try:
        soup = BeautifulSoup(html, "lxml")
    except Exception:
        return ""
    for tag in soup(["script", "style", "noscript", "template"]):
        tag.decompose()
    text = soup.get_text(separator=" ", strip=True)
    return " ".join(text.split())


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
