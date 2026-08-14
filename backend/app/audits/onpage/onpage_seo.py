"""On-Page SEO audit plugin.

Page-level content/markup checks: titles, meta descriptions, heading
structure, image alt text, and anchor text quality. Deterministic checks
(missing tags, duplicates, missing/multiple H1s, missing alt) use high
confidence; pattern-based heuristics (heading hierarchy skips, generic
anchor text) are explicitly lower-confidence per the plugin contract.
"""

from __future__ import annotations

import re
from collections import defaultdict

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.core.enums import Severity

_MAX_AFFECTED_URLS = 200

_TITLE_MIN = 50
_TITLE_MAX = 60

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
        "Edit the page's HTML/template directly to add or correct the affected tag(s) "
        "in the <head> or body markup."
    )
}


@register_plugin
class OnPageSEOAuditPlugin(AuditPlugin):
    plugin_id = "onpage_seo"
    display_name = "On-Page SEO"

    def run(self, context: ScanContext) -> list[Issue]:
        pages = [p for p in (context.pages or []) if _status_class(p.get("status_code")) == 2]
        issues: list[Issue] = []

        issues.extend(self._check_titles(pages))
        issues.extend(self._check_meta_descriptions(pages))
        issues.extend(self._check_headings(pages))
        issues.extend(self._check_images(pages))
        issues.extend(self._check_anchor_text(pages))

        return issues

    # -- titles ------------------------------------------------------------

    def _check_titles(self, pages: list[dict]) -> list[Issue]:
        issues: list[Issue] = []

        missing = [p for p in pages if not (p.get("title") or "").strip()]
        if missing:
            issues.append(self._missing_title_issue(missing))

        length_offenders = [
            p for p in pages
            if (p.get("title") or "").strip()
            and not (_TITLE_MIN <= len((p.get("title") or "").strip()) <= _TITLE_MAX)
        ]
        if length_offenders:
            issues.append(self._title_length_issue(length_offenders))

        by_title: dict[str, list[dict]] = defaultdict(list)
        for p in pages:
            title = (p.get("title") or "").strip()
            if title:
                by_title[title.lower()].append(p)
        duplicates = {t: group for t, group in by_title.items() if len(group) > 1}
        if duplicates:
            issues.append(self._duplicate_title_issue(duplicates))

        return issues

    def _missing_title_issue(self, offenders: list[dict]) -> Issue:
        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(description=f"{p.get('url')} has no <title> tag or an empty title.", source_url=p.get("url"))
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return Issue(
            rule_id="onpage_seo.title_missing",
            category="On-Page SEO",
            title="Pages missing a title tag",
            description=f"{len(offenders)} page(s) have no <title> tag or an empty one.",
            evidence=evidence,
            affected_urls=affected_urls,
            severity=Severity.HIGH,
            business_impact=(
                "Search results and browser tabs will show a blank or auto-generated title "
                "for these pages, hurting click-through rate."
            ),
            seo_impact=(
                "The title tag is one of the strongest on-page relevance signals used in "
                "ranking and is the primary text shown as the search result headline; a "
                "missing title removes that signal entirely."
            ),
            confidence_score=1.0,
            implementation_guidance="Add a unique, descriptive <title> tag (50-60 characters) to the page <head>.",
            google_doc_url="https://developers.google.com/search/docs/appearance/title-link",
            tech_stack_guidance={
                **_MANUAL_GUIDANCE,
                "nextjs": "Set `title` in `generateMetadata()` (App Router) or `next/head`'s <title> (Pages Router).",
                "react": "Set the <title> tag via react-helmet (or equivalent) in the page component.",
                "wordpress": "Edit via Yoast/RankMath SEO plugin's Title field for the page/post.",
                "shopify": "Edit the page/product/collection's SEO title field in the Shopify admin, or theme.liquid's <title> tag.",
                "webflow": "Use Webflow's Page Settings SEO panel Title Tag field.",
            },
        )

    def _title_length_issue(self, offenders: list[dict]) -> Issue:
        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=f"{p.get('url')} title is {len((p.get('title') or '').strip())} characters: \"{p.get('title')}\"",
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return Issue(
            rule_id="onpage_seo.title_length",
            category="On-Page SEO",
            title="Title tags outside the recommended length range",
            description=(
                f"{len(offenders)} page(s) have a title tag shorter than {_TITLE_MIN} or "
                f"longer than {_TITLE_MAX} characters. This is a general guideline based on "
                "typical search result truncation, not a hard ranking rule — some short or "
                "long titles are perfectly fine."
            ),
            evidence=evidence,
            affected_urls=affected_urls,
            severity=Severity.INFO,
            business_impact=(
                "Titles significantly longer than ~60 characters are commonly truncated with "
                "an ellipsis in search results, which can obscure the value proposition and "
                "reduce click-through rate."
            ),
            seo_impact=(
                "Very short titles may under-use available space to signal relevance; very "
                "long titles risk truncation in the SERP snippet. Google itself does not "
                "enforce a strict character limit — this is a UX/CTR guideline."
            ),
            confidence_score=0.8,
            implementation_guidance=(
                f"Rewrite the title to fall within roughly {_TITLE_MIN}-{_TITLE_MAX} characters "
                "while keeping it unique and descriptive of the page's actual content."
            ),
            google_doc_url="https://developers.google.com/search/docs/appearance/title-link",
            tech_stack_guidance=_MANUAL_GUIDANCE,
        )

    def _duplicate_title_issue(self, duplicates: dict[str, list[dict]]) -> Issue:
        all_urls = [p.get("url", "") for group in duplicates.values() for p in group]
        affected_urls, truncated = _dedup_urls(all_urls)

        evidence = []
        for title, group in list(duplicates.items())[:10]:
            evidence.append(
                Evidence(
                    description=f"{len(group)} pages share the title \"{title}\": " + ", ".join(p.get("url", "") for p in group[:5]),
                    raw_data={"title": title, "urls": [p.get("url") for p in group]},
                )
            )
        if truncated or len(duplicates) > 10:
            evidence.append(_truncation_note(len(all_urls)))

        return Issue(
            rule_id="onpage_seo.title_duplicate",
            category="On-Page SEO",
            title="Duplicate title tags across multiple pages",
            description=f"{len(duplicates)} distinct title(s) are each reused across 2+ different pages.",
            evidence=evidence,
            affected_urls=affected_urls,
            severity=Severity.MEDIUM,
            business_impact=(
                "Searchers cannot distinguish these pages from each other in search results, "
                "making it harder to find and click the specific page they want."
            ),
            seo_impact=(
                "Duplicate titles make it harder for Google to determine which page is most "
                "relevant for a given query, potentially causing the wrong page to rank or "
                "pages to compete against each other."
            ),
            confidence_score=1.0,
            implementation_guidance="Write a unique, page-specific title for each URL that reflects its distinct content.",
            google_doc_url="https://developers.google.com/search/docs/appearance/title-link",
            tech_stack_guidance=_MANUAL_GUIDANCE,
        )

    # -- meta descriptions ---------------------------------------------------

    def _check_meta_descriptions(self, pages: list[dict]) -> list[Issue]:
        issues: list[Issue] = []

        missing = [p for p in pages if not (p.get("meta_description") or "").strip()]
        if missing:
            affected_urls, truncated = _dedup_urls([p.get("url", "") for p in missing])
            evidence = [
                Evidence(description=f"{p.get('url')} has no meta description or an empty one.", source_url=p.get("url"))
                for p in missing[:20]
            ]
            if truncated:
                evidence.append(_truncation_note(len(missing)))
            issues.append(
                Issue(
                    rule_id="onpage_seo.meta_description_missing",
                    category="On-Page SEO",
                    title="Pages missing a meta description",
                    description=f"{len(missing)} page(s) have no meta description tag.",
                    evidence=evidence,
                    affected_urls=affected_urls,
                    severity=Severity.MEDIUM,
                    business_impact=(
                        "Without a meta description, Google auto-generates a search snippet "
                        "from page content, which is often less compelling than deliberate "
                        "marketing copy and can reduce click-through rate."
                    ),
                    seo_impact=(
                        "Meta descriptions are not a direct ranking factor, but they strongly "
                        "influence click-through rate from the search results page, which is "
                        "an indirect performance signal."
                    ),
                    confidence_score=1.0,
                    implementation_guidance=(
                        "Add a unique <meta name=\"description\"> tag (roughly 120-160 "
                        "characters) summarizing the page's actual content."
                    ),
                    google_doc_url="https://developers.google.com/search/docs/appearance/snippet",
                    tech_stack_guidance={
                        **_MANUAL_GUIDANCE,
                        "nextjs": "Set `description` in `generateMetadata()` or `next/head`.",
                        "wordpress": "Edit via Yoast/RankMath SEO plugin's Meta Description field.",
                        "shopify": "Edit the page/product/collection's SEO description field in the Shopify admin.",
                        "webflow": "Use Webflow's Page Settings SEO panel Meta Description field.",
                    },
                )
            )

        by_desc: dict[str, list[dict]] = defaultdict(list)
        for p in pages:
            desc = (p.get("meta_description") or "").strip()
            if desc:
                by_desc[desc.lower()].append(p)
        duplicates = {d: group for d, group in by_desc.items() if len(group) > 1}
        if duplicates:
            all_urls = [p.get("url", "") for group in duplicates.values() for p in group]
            affected_urls, truncated = _dedup_urls(all_urls)
            evidence = []
            for desc, group in list(duplicates.items())[:10]:
                evidence.append(
                    Evidence(
                        description=f"{len(group)} pages share the same meta description: " + ", ".join(p.get("url", "") for p in group[:5]),
                        raw_data={"meta_description": desc, "urls": [p.get("url") for p in group]},
                    )
                )
            if truncated or len(duplicates) > 10:
                evidence.append(_truncation_note(len(all_urls)))
            issues.append(
                Issue(
                    rule_id="onpage_seo.meta_description_duplicate",
                    category="On-Page SEO",
                    title="Duplicate meta descriptions across multiple pages",
                    description=f"{len(duplicates)} distinct meta description(s) are each reused across 2+ pages.",
                    evidence=evidence,
                    affected_urls=affected_urls,
                    severity=Severity.LOW,
                    business_impact=(
                        "Identical snippets in search results make it harder for users to "
                        "tell these pages apart before clicking."
                    ),
                    seo_impact=(
                        "Duplicate descriptions are not directly penalized, but they forgo the "
                        "click-through-rate benefit of a page-specific, compelling snippet, and "
                        "Google may choose to ignore them in favor of an auto-generated one."
                    ),
                    confidence_score=1.0,
                    implementation_guidance="Write a unique meta description for each page reflecting its specific content.",
                    google_doc_url="https://developers.google.com/search/docs/appearance/snippet",
                    tech_stack_guidance=_MANUAL_GUIDANCE,
                )
            )

        return issues

    # -- headings ------------------------------------------------------------

    def _check_headings(self, pages: list[dict]) -> list[Issue]:
        issues: list[Issue] = []

        no_h1 = []
        multiple_h1 = []
        skip_offenders = []

        for p in pages:
            headings = p.get("headings") or []
            h1_count = sum(1 for h in headings if h.get("level") == 1)
            if h1_count == 0:
                no_h1.append(p)
            elif h1_count > 1:
                multiple_h1.append(p)

            if _has_heading_skip(headings):
                skip_offenders.append(p)

        if no_h1:
            affected_urls, truncated = _dedup_urls([p.get("url", "") for p in no_h1])
            evidence = [
                Evidence(description=f"{p.get('url')} has no H1 heading.", source_url=p.get("url")) for p in no_h1[:20]
            ]
            if truncated:
                evidence.append(_truncation_note(len(no_h1)))
            issues.append(
                Issue(
                    rule_id="onpage_seo.h1_missing",
                    category="On-Page SEO",
                    title="Pages missing an H1 heading",
                    description=f"{len(no_h1)} page(s) have no H1 element.",
                    evidence=evidence,
                    affected_urls=affected_urls,
                    severity=Severity.MEDIUM,
                    business_impact="Visitors lose a clear, prominent statement of what the page is about, hurting scannability and trust.",
                    seo_impact="The H1 is a strong topical signal reinforcing the page's primary subject; omitting it removes a heading-level relevance cue for search engines.",
                    confidence_score=1.0,
                    implementation_guidance="Add a single, descriptive H1 heading near the top of the page's main content.",
                    tech_stack_guidance=_MANUAL_GUIDANCE,
                )
            )

        if multiple_h1:
            affected_urls, truncated = _dedup_urls([p.get("url", "") for p in multiple_h1])
            evidence = [
                Evidence(
                    description=f"{p.get('url')} has {sum(1 for h in (p.get('headings') or []) if h.get('level') == 1)} H1 elements.",
                    raw_data={"h1_texts": [h.get("text") for h in (p.get("headings") or []) if h.get("level") == 1]},
                    source_url=p.get("url"),
                )
                for p in multiple_h1[:20]
            ]
            if truncated:
                evidence.append(_truncation_note(len(multiple_h1)))
            issues.append(
                Issue(
                    rule_id="onpage_seo.h1_multiple",
                    category="On-Page SEO",
                    title="Pages with multiple H1 headings",
                    description=f"{len(multiple_h1)} page(s) have more than one H1 element.",
                    evidence=evidence,
                    affected_urls=affected_urls,
                    severity=Severity.LOW,
                    business_impact="Multiple competing top-level headings can confuse readers about the page's primary topic.",
                    seo_impact="While modern HTML5 permits multiple H1s, having a single clear H1 remains best practice for signaling one primary topic per page.",
                    confidence_score=0.75,
                    implementation_guidance="Keep one primary H1 reflecting the page's main topic; demote other top-level headings to H2 or lower.",
                    tech_stack_guidance=_MANUAL_GUIDANCE,
                )
            )

        if skip_offenders:
            affected_urls, truncated = _dedup_urls([p.get("url", "") for p in skip_offenders])
            evidence = [
                Evidence(
                    description=f"{p.get('url')} skips a heading level in its structure (e.g. H1 followed directly by H3).",
                    raw_data={"headings": p.get("headings")},
                    source_url=p.get("url"),
                )
                for p in skip_offenders[:20]
            ]
            if truncated:
                evidence.append(_truncation_note(len(skip_offenders)))
            issues.append(
                Issue(
                    rule_id="onpage_seo.heading_hierarchy_skip",
                    category="On-Page SEO",
                    title="Heading hierarchy skips a level (heuristic)",
                    description=(
                        f"{len(skip_offenders)} page(s) appear to skip a heading level (e.g. an "
                        "H1 followed directly by an H3 with no H2 in between). This is a "
                        "heuristic structural check based on heading order alone, not a full "
                        "DOM-nesting analysis, and may include false positives for legitimately "
                        "sectioned content."
                    ),
                    evidence=evidence,
                    affected_urls=affected_urls,
                    severity=Severity.LOW,
                    business_impact="Skipped heading levels make the content harder to scan and can degrade the experience for screen-reader users who navigate by heading level.",
                    seo_impact="A clean, sequential heading hierarchy helps search engines and assistive technology parse the page's content structure and topical sections.",
                    confidence_score=0.6,
                    implementation_guidance="Restructure headings so each level increases by at most one step at a time (H1 -> H2 -> H3), without skipping levels.",
                    tech_stack_guidance=_MANUAL_GUIDANCE,
                )
            )

        return issues

    # -- images ------------------------------------------------------------

    def _check_images(self, pages: list[dict]) -> list[Issue]:
        offenders = []
        total_missing = 0
        for p in pages:
            images = p.get("images") or []
            missing_alt = [img for img in images if not (img.get("alt") or "").strip()]
            if missing_alt:
                offenders.append((p, missing_alt))
                total_missing += len(missing_alt)

        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p, _ in offenders])
        evidence = [
            Evidence(
                description=f"{p.get('url')} has {len(missing_alt)} image(s) with missing/empty alt text.",
                raw_data={"missing_alt_srcs": [img.get("src") for img in missing_alt[:10]]},
                source_url=p.get("url"),
            )
            for p, missing_alt in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="onpage_seo.images_missing_alt",
                category="On-Page SEO",
                title="Images missing alt text",
                description=(
                    f"{total_missing} image(s) across {len(offenders)} page(s) have no alt "
                    "attribute or an empty one."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.MEDIUM,
                business_impact=(
                    "Screen-reader users cannot understand what these images depict, and "
                    "images fail to display any description if they fail to load."
                ),
                seo_impact=(
                    "Alt text is a key accessibility requirement and also the primary signal "
                    "search engines use to understand and index image content for Google "
                    "Images and general page relevance."
                ),
                confidence_score=1.0,
                implementation_guidance=(
                    "Add concise, descriptive alt attributes to each image reflecting its "
                    "actual content or function (use alt=\"\" only for purely decorative images)."
                ),
                google_doc_url="https://developers.google.com/search/docs/appearance/google-images",
                tech_stack_guidance={
                    **_MANUAL_GUIDANCE,
                    "wordpress": "Add alt text via the Media Library or block editor image settings.",
                    "shopify": "Add alt text via the Shopify admin's image/media alt text field on products, collections, or theme sections.",
                    "webflow": "Add alt text via the Webflow Assets panel or the image element's settings.",
                },
            )
        ]

    # -- anchor text ------------------------------------------------------

    def _check_anchor_text(self, pages: list[dict]) -> list[Issue]:
        offenders = []
        total_generic = 0
        for p in pages:
            links = p.get("internal_links") or []
            generic = [
                link for link in links
                if (link.get("anchor_text") or "").strip().lower() in _GENERIC_ANCHOR_PHRASES
            ]
            if generic:
                offenders.append((p, generic))
                total_generic += len(generic)

        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p, _ in offenders])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')} contains {len(generic)} internal link(s) with generic "
                    f"anchor text (e.g. \"{generic[0].get('anchor_text')}\")."
                ),
                raw_data={"generic_links": [g.get("href") for g in generic[:10]]},
                source_url=p.get("url"),
            )
            for p, generic in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="onpage_seo.generic_anchor_text",
                category="On-Page SEO",
                title="Generic, non-descriptive internal link anchor text (heuristic)",
                description=(
                    f"{total_generic} internal link(s) across {len(offenders)} page(s) use "
                    "generic anchor text (e.g. \"click here\", \"read more\") instead of "
                    "descriptive text. This is a heuristic pattern match against a fixed list "
                    "of common generic phrases, not an exhaustive linguistic analysis."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.LOW,
                business_impact=(
                    "Generic anchor text gives visitors and screen-reader users (who often "
                    "navigate by jumping between links) no indication of what the linked page "
                    "contains before clicking."
                ),
                seo_impact=(
                    "Anchor text is a meaningful relevance signal Google uses to understand "
                    "the linked page's topic; generic phrases waste that signal compared to "
                    "descriptive, keyword-relevant anchor text."
                ),
                confidence_score=0.55,
                implementation_guidance=(
                    "Replace generic anchor phrases with descriptive text that indicates what "
                    "the destination page is about (e.g. \"read our pricing guide\" instead of "
                    "\"click here\")."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/links-crawlable",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]


def _has_heading_skip(headings: list[dict]) -> bool:
    prev_level: int | None = None
    for h in headings:
        level = h.get("level")
        if not isinstance(level, int):
            continue
        if prev_level is not None and level > prev_level + 1:
            return True
        prev_level = level
    return False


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
