"""E-E-A-T signal audit plugin.

E-E-A-T (Experience, Expertise, Authoritativeness, Trustworthiness) is a
concept from Google's Search Quality Rater Guidelines used by human raters —
it is NOT a directly measurable algorithm or a metric Google exposes. So
every finding in this plugin (with ONE exception) is an observable *proxy*
for an E-E-A-T signal, not a measurement of E-E-A-T itself, and every such
Issue is capped at confidence <= 0.6 and says so plainly in its description.

The single exception is the HTTPS check: whether a page is served over HTTPS
is directly observable from its URL scheme, so that one is hard evidence at
confidence 1.0 and is called out as the only non-heuristic check here.
"""

from __future__ import annotations

from urllib.parse import urlparse

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.core.enums import Severity

_MAX_AFFECTED_URLS = 200

# Content-page heuristic: a 2xx page with a real body worth judging for E-E-A-T.
_CONTENT_MIN_WORDS = 250

_ABOUT_PATTERNS = ("about", "about-us", "who-we-are", "our-story", "team")
_CONTACT_PATTERNS = ("contact", "contact-us", "get-in-touch", "support")
_PRIVACY_PATTERNS = ("privacy", "privacy-policy", "legal", "terms")

_PERSON_TYPES = {"person"}
_AUTHOR_KEYS = ("author", "creator")
_REVIEW_TYPES = {"review", "aggregaterating"}

_MANUAL_GUIDANCE = {
    "manual": (
        "Add the missing trust element (author byline, About/Contact/Privacy "
        "page, outbound citation, or review markup) directly in the page "
        "template or content."
    )
}


@register_plugin
class EEATAuditPlugin(AuditPlugin):
    plugin_id = "eeat"
    display_name = "E-E-A-T Signals"

    def run(self, context: ScanContext) -> list[Issue]:
        pages = [p for p in (context.pages or []) if _status_class(p.get("status_code")) == 2]
        content_pages = [p for p in pages if _is_content_page(p)]
        issues: list[Issue] = []

        issues.extend(self._check_missing_author(content_pages))
        issues.extend(self._check_key_pages(pages))
        issues.extend(self._check_missing_citations(content_pages))
        issues.extend(self._check_missing_reviews(pages))
        issues.extend(self._check_https(context, pages))

        return issues

    # -- author / Person schema (heuristic proxy) --------------------------

    def _check_missing_author(self, content_pages: list[dict]) -> list[Issue]:
        offenders = [p for p in content_pages if not _has_author_signal(p)]
        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')} is a content page (~{_word_count(p)} words) with no author "
                    "byline detectable via Person schema or an author/creator property in its "
                    "structured data."
                ),
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="eeat.missing_author",
                category="E-E-A-T Signals",
                title="Content pages without a detectable author (heuristic proxy)",
                description=(
                    f"{len(offenders)} content page(s) expose no author signal (no Person "
                    "schema and no author/creator property in JSON-LD). This is a heuristic "
                    "proxy for the 'Expertise/Experience' facet of E-E-A-T, a Google rater "
                    "guideline concept rather than a measurable algorithm — a visible byline in "
                    "plain HTML that isn't marked up in structured data would not be detected "
                    "here, so verify before acting."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.LOW,
                business_impact=(
                    "Content with no visible, credentialed author is harder for readers to "
                    "trust, especially for advice, health, finance, or other consequential "
                    "topics where 'who wrote this' materially affects credibility."
                ),
                seo_impact=(
                    "Clear authorship helps human quality raters and downstream systems assess "
                    "expertise and experience; absent any author signal, that assessment has "
                    "less to work with."
                ),
                confidence_score=0.4,
                implementation_guidance=(
                    "Add a visible author byline linking to an author bio/profile, and mark it "
                    "up with Article `author` referencing a Person (ideally with sameAs links "
                    "and credentials) in JSON-LD."
                ),
                google_doc_url="https://developers.google.com/search/docs/appearance/structured-data/article",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- About / Contact / Privacy pages (observable proxy) ----------------

    def _check_key_pages(self, pages: list[dict]) -> list[Issue]:
        paths = [urlparse(p.get("url", "")).path.lower() for p in pages]

        missing_kinds: list[str] = []
        for label, patterns in (
            ("About", _ABOUT_PATTERNS),
            ("Contact", _CONTACT_PATTERNS),
            ("Privacy/Legal", _PRIVACY_PATTERNS),
        ):
            if not any(_path_matches(path, patterns) for path in paths):
                missing_kinds.append(label)

        if not missing_kinds:
            return []

        evidence = [
            Evidence(
                description=(
                    f"No crawled URL matched a {kind} page pattern across {len(pages)} "
                    "successfully-crawled page(s)."
                ),
                raw_data={"kind": kind},
            )
            for kind in missing_kinds
        ]

        return [
            Issue(
                rule_id="eeat.missing_trust_pages",
                category="E-E-A-T Signals",
                title="Missing About / Contact / Privacy trust pages",
                description=(
                    f"The crawl found no {', '.join(missing_kinds)} page. Presence of these "
                    "pages is directly observable from the crawled URL set, but their absence "
                    "is used here as a heuristic proxy for the 'Trustworthiness' facet of "
                    "E-E-A-T — a Google rater guideline concept, not a measurable algorithm. "
                    "The crawl may also simply not have reached a page that exists behind "
                    "unusual navigation."
                ),
                evidence=evidence,
                affected_urls=[context_root(pages)] if pages else [],
                severity=Severity.MEDIUM,
                business_impact=(
                    "Missing About/Contact/Privacy pages make a site look less legitimate to "
                    "visitors and can block trust-sensitive conversions and, for e-commerce, "
                    "payment-provider or platform requirements."
                ),
                seo_impact=(
                    "Standard trust pages are among the basic signals human quality raters look "
                    "for when judging a site's trustworthiness and legitimacy; their absence is "
                    "a common weak point for otherwise-fine sites."
                ),
                confidence_score=0.6,
                implementation_guidance=(
                    "Publish clear About, Contact, and Privacy Policy pages, link them from the "
                    "global header or footer, and ensure they are internally linked so crawlers "
                    "discover them."
                ),
                google_doc_url="https://developers.google.com/search/docs/fundamentals/creating-helpful-content",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # NB: the above uses the site root (scheme://host) as the single affected
    # URL because the finding is site-wide, not tied to one crawled page.

    # -- outbound citations (heuristic proxy) ------------------------------

    def _check_missing_citations(self, content_pages: list[dict]) -> list[Issue]:
        offenders = [
            p for p in content_pages
            if not [
                link for link in (p.get("external_links") or [])
                if _is_http_url(link.get("href"))
            ]
        ]
        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=f"{p.get('url')} (~{_word_count(p)} words) contains no outbound external links.",
                raw_data={"external_link_count": len(p.get("external_links") or [])},
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="eeat.no_outbound_citations",
                category="E-E-A-T Signals",
                title="Content pages with no outbound citations (heuristic proxy)",
                description=(
                    f"{len(offenders)} content page(s) link to no external sources at all. This "
                    "is a low-confidence heuristic proxy for the 'Authoritativeness' facet of "
                    "E-E-A-T — a Google rater guideline concept, not a measurable algorithm. "
                    "Outbound links are only a weak, indirect signal and plenty of excellent "
                    "pages cite nothing, so treat this as a soft prompt, not a defect."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.LOW,
                business_impact=(
                    "Substantive claims without references to authoritative sources can read as "
                    "unsupported opinion, reducing reader trust on research-backed topics."
                ),
                seo_impact=(
                    "Citing reputable primary sources helps demonstrate that content is "
                    "well-researched; a total absence of citations on in-depth pages is a mild "
                    "authoritativeness weakness relative to better-referenced competitors."
                ),
                confidence_score=0.3,
                implementation_guidance=(
                    "Where content makes factual or statistical claims, cite authoritative "
                    "primary sources with descriptive outbound links. Do not add links "
                    "artificially to pages that make no claims needing support."
                ),
                google_doc_url=None,
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- Review / AggregateRating trust markup (heuristic proxy) -----------

    def _check_missing_reviews(self, pages: list[dict]) -> list[Issue]:
        has_review = any(_has_review_signal(p) for p in pages)
        if has_review:
            return []

        evidence = [
            Evidence(
                description=(
                    f"No Review or AggregateRating structured data was found on any of the "
                    f"{len(pages)} successfully-crawled page(s)."
                ),
                raw_data={"pages_scanned": len(pages)},
            )
        ]

        return [
            Issue(
                rule_id="eeat.no_review_signals",
                category="E-E-A-T Signals",
                title="No Review / AggregateRating trust markup site-wide (heuristic proxy)",
                description=(
                    "No Review or AggregateRating schema was found anywhere in the crawl. This "
                    "is a heuristic proxy for the 'Trustworthiness' facet of E-E-A-T — a Google "
                    "rater guideline concept, not a measurable algorithm — and is only relevant "
                    "for sites where reviews/ratings are genuinely applicable (products, local "
                    "businesses, services). It is expected and fine for many editorial or "
                    "informational sites to have none."
                ),
                evidence=evidence,
                affected_urls=[context_root(pages)] if pages else [],
                severity=Severity.INFO,
                business_impact=(
                    "For products or services, visible ratings and reviews are a strong social "
                    "proof driver of conversion; having none marked up leaves that trust cue "
                    "off the table both on-site and in search."
                ),
                seo_impact=(
                    "Where applicable, Review/AggregateRating markup can enable rich-result star "
                    "ratings in search, improving click-through; its absence forgoes that "
                    "enhancement (but is irrelevant for content types where reviews don't fit)."
                ),
                confidence_score=0.35,
                implementation_guidance=(
                    "If the site sells products or services, collect genuine reviews and add "
                    "valid Review/AggregateRating structured data per Google's guidelines. Never "
                    "add fake or self-serving review markup — that violates the guidelines."
                ),
                google_doc_url="https://developers.google.com/search/docs/appearance/structured-data/review-snippet",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- HTTPS (the one hard-evidence check, confidence 1.0) ---------------

    def _check_https(self, context: ScanContext, pages: list[dict]) -> list[Issue]:
        offenders = [
            p for p in pages
            if urlparse(p.get("final_url") or p.get("url") or "").scheme == "http"
        ]
        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=f"{p.get('url')} is served over plain HTTP (final URL: {p.get('final_url') or p.get('url')}).",
                raw_data={"final_url": p.get("final_url") or p.get("url")},
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="eeat.no_https",
                category="E-E-A-T Signals",
                title="Pages served over insecure HTTP",
                description=(
                    f"{len(offenders)} page(s) are served over plain HTTP rather than HTTPS. "
                    "Unlike the other checks in this plugin, this is NOT a heuristic proxy — the "
                    "URL scheme is directly observable, so this is hard evidence at full "
                    "confidence. HTTPS is a baseline trust and security requirement."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.HIGH,
                business_impact=(
                    "Modern browsers display a 'Not Secure' warning on HTTP pages, which "
                    "actively deters visitors and blocks trust for any form, login, or payment."
                ),
                seo_impact=(
                    "HTTPS is a long-confirmed lightweight ranking signal and a hard requirement "
                    "for secure features; serving content over HTTP undermines both security and "
                    "the most basic layer of site trustworthiness."
                ),
                confidence_score=1.0,
                implementation_guidance=(
                    "Install a valid TLS certificate, serve all pages over HTTPS, and 301-"
                    "redirect every HTTP URL to its HTTPS equivalent (add HSTS once verified)."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/https",
                tech_stack_guidance={
                    **_MANUAL_GUIDANCE,
                    "wordpress": "Set the Site/Home URL to https, install an SSL plugin (e.g. Really Simple SSL), and force HTTPS redirects.",
                    "shopify": "Shopify provisions TLS automatically; ensure the store/domain is configured to force HTTPS.",
                    "webflow": "Enable SSL in Webflow site Hosting settings and republish.",
                },
            )
        ]


# -- helpers ---------------------------------------------------------------


def _word_count(page: dict) -> int:
    wc = page.get("word_count")
    if isinstance(wc, int):
        return wc
    text = page.get("text_content")
    return len(text.split()) if isinstance(text, str) else 0


def _is_content_page(page: dict) -> bool:
    return _word_count(page) >= _CONTENT_MIN_WORDS


def _has_author_signal(page: dict) -> bool:
    for node in _jsonld_nodes(page):
        if _node_types(node) & _PERSON_TYPES:
            return True
        for key in _AUTHOR_KEYS:
            if node.get(key):
                return True
    return False


def _has_review_signal(page: dict) -> bool:
    for node in _jsonld_nodes(page):
        if _node_types(node) & _REVIEW_TYPES:
            return True
        # A rating nested on any node (e.g. Product.aggregateRating) also counts.
        if node.get("aggregateRating") or node.get("review"):
            return True
    return False


def _node_types(node: dict) -> set[str]:
    raw = node.get("@type") or node.get("type")
    result: set[str] = set()
    if isinstance(raw, str):
        result.add(raw.split("/")[-1].split(":")[-1].lower())
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, str):
                result.add(item.split("/")[-1].split(":")[-1].lower())
    return result


def _jsonld_nodes(page: dict) -> list[dict]:
    nodes: list[dict] = []
    for item in page.get("structured_data") or []:
        if not isinstance(item, dict):
            continue
        if item.get("syntax") not in (None, "json-ld"):
            continue
        graph = item.get("@graph")
        if isinstance(graph, list):
            nodes.extend(n for n in graph if isinstance(n, dict))
        nodes.append(item)
    return nodes


def _path_matches(path: str, patterns: tuple[str, ...]) -> bool:
    segments = [seg for seg in path.strip("/").split("/") if seg]
    for seg in segments:
        stem = seg.rsplit(".", 1)[0]  # drop a trailing extension like .html
        if stem in patterns:
            return True
    return False


def _is_http_url(href: str | None) -> bool:
    return isinstance(href, str) and urlparse(href).scheme in ("http", "https")


def context_root(pages: list[dict]) -> str:
    parsed = urlparse(pages[0].get("url", ""))
    return f"{parsed.scheme}://{parsed.netloc}" if parsed.netloc else pages[0].get("url", "")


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
            f"{total} total affected items were found; the list has been truncated to the "
            f"first {_MAX_AFFECTED_URLS} for readability."
        )
    )
