"""Content Quality audit plugin.

Content-body-level checks driven entirely by real crawled `PageRecord`
fields (`word_count`, `text_content`, `structured_data`, `headings`):

- Thin content: pages below a word-count floor, with severity scaled by
  how thin they are. Deterministic word counts, but the "too thin" *floor*
  is a heuristic, so confidence stays below 0.7 per the plugin contract.
- Near-duplicate bodies: k-shingle Jaccard similarity over `text_content`,
  flagging page pairs above a similarity threshold (heuristic).
- Readability: textstat Flesch Reading Ease over `text_content` — an
  explicit heuristic proxy, NOT a Google ranking factor.
- Content freshness: JSON-LD `datePublished` / `dateModified` staleness,
  deliberately conservative and low-confidence (an old date does not prove
  the content itself is stale).

Intentionally NOT re-checked here: duplicate *titles* and duplicate *meta
descriptions*. Those are already covered deterministically by the on-page
plugin (`onpage_seo.title_duplicate` / `onpage_seo.meta_description_duplicate`),
so re-flagging them would double-count the same finding. This plugin only
looks at the rendered body text and structured-data dates.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from itertools import combinations
from typing import Any

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.core.enums import Severity

try:  # textstat is a declared dependency, but degrade gracefully if absent.
    import textstat  # type: ignore
except ImportError:  # pragma: no cover - environment without the optional dep
    textstat = None

_MAX_AFFECTED_URLS = 200

_THIN_CONTENT_FLOOR = 300
_SHINGLE_K = 5
_NEAR_DUP_THRESHOLD = 0.8
_NEAR_DUP_MAX_PAGES = 150  # cap the O(n^2) pairwise comparison
_MIN_WORDS_FOR_DUP = 50  # too little text to judge similarity meaningfully
_FLESCH_HARD_FLOOR = 30.0  # below ~30 is "very difficult" on the Flesch scale
_STALE_AFTER_DAYS = 730  # ~2 years; conservative freshness window

# Today is resolved once per run so evidence text and the cutoff agree.
_NOW = datetime.now(timezone.utc)

_MANUAL_GUIDANCE = {
    "manual": (
        "Review and edit the page's body content directly to add depth, "
        "restructure for clarity, or refresh outdated material."
    )
}


@register_plugin
class ContentQualityAuditPlugin(AuditPlugin):
    plugin_id = "content_quality"
    display_name = "Content Quality"

    def run(self, context: ScanContext) -> list[Issue]:
        pages = [p for p in (context.pages or []) if _status_class(p.get("status_code")) == 2]
        issues: list[Issue] = []

        issues.extend(self._check_thin_content(pages))
        issues.extend(self._check_near_duplicates(pages))
        issues.extend(self._check_readability(pages))
        issues.extend(self._check_freshness(pages))

        return issues

    # -- thin content ------------------------------------------------------

    def _check_thin_content(self, pages: list[dict]) -> list[Issue]:
        # Bucket by thinness so severity scales with how little content there is.
        buckets: dict[Severity, list[tuple[dict, int]]] = {
            Severity.MEDIUM: [],  # < 100 words
            Severity.LOW: [],     # 100-199 words
            Severity.INFO: [],    # 200-299 words
        }
        for page in pages:
            wc = _word_count(page)
            if wc is None or wc >= _THIN_CONTENT_FLOOR:
                continue
            if wc < 100:
                buckets[Severity.MEDIUM].append((page, wc))
            elif wc < 200:
                buckets[Severity.LOW].append((page, wc))
            else:
                buckets[Severity.INFO].append((page, wc))

        issues: list[Issue] = []
        labels = {
            Severity.MEDIUM: ("severely thin", "fewer than 100"),
            Severity.LOW: ("thin", "100-199"),
            Severity.INFO: ("borderline thin", "200-299"),
        }
        for severity, offenders in buckets.items():
            if not offenders:
                continue
            label, band = labels[severity]
            affected_urls, truncated = _dedup_urls([p.get("url", "") for p, _ in offenders])
            evidence = [
                Evidence(
                    description=f"{p.get('url')} has ~{wc} words of body text.",
                    raw_data={"word_count": wc},
                    source_url=p.get("url"),
                )
                for p, wc in offenders[:20]
            ]
            if truncated:
                evidence.append(_truncation_note(len(offenders)))
            issues.append(
                Issue(
                    rule_id=f"content_quality.thin_content_{severity.value}",
                    category="Content Quality",
                    title=f"{label.capitalize()} content pages ({band} words)",
                    description=(
                        f"{len(offenders)} page(s) have {band} words of body text, which is "
                        f"below the {_THIN_CONTENT_FLOOR}-word guideline this check uses. This "
                        "is a heuristic word-count floor, not a hard ranking threshold — some "
                        "short pages (e.g. contact or login pages) are legitimately brief, so "
                        "review each before acting."
                    ),
                    evidence=evidence,
                    affected_urls=affected_urls,
                    severity=severity,
                    business_impact=(
                        "Pages with very little content give visitors few reasons to stay or "
                        "convert, and are easily out-competed by more comprehensive resources "
                        "answering the same intent."
                    ),
                    seo_impact=(
                        "Thin pages struggle to demonstrate topical depth and can be seen as "
                        "low-value; at scale they risk dragging on the site's overall "
                        "helpful-content assessment rather than ranking on their own."
                    ),
                    confidence_score=0.6,
                    implementation_guidance=(
                        "Expand genuinely thin pages with substantive, original detail that "
                        "serves the visitor's intent, or consolidate several near-empty pages "
                        "into one stronger page and redirect the rest."
                    ),
                    google_doc_url="https://developers.google.com/search/docs/fundamentals/creating-helpful-content",
                    tech_stack_guidance=_MANUAL_GUIDANCE,
                )
            )
        return issues

    # -- near-duplicate bodies --------------------------------------------

    def _check_near_duplicates(self, pages: list[dict]) -> list[Issue]:
        candidates: list[tuple[dict, frozenset[int]]] = []
        for page in pages:
            text = (page.get("text_content") or "").strip()
            if not text:
                continue
            wc = _word_count(page)
            if wc is None or wc < _MIN_WORDS_FOR_DUP:
                continue
            shingles = _shingles(text, _SHINGLE_K)
            if shingles:
                candidates.append((page, shingles))

        truncated_input = len(candidates) > _NEAR_DUP_MAX_PAGES
        candidates = candidates[:_NEAR_DUP_MAX_PAGES]
        if len(candidates) < 2:
            return []

        pairs: list[tuple[str, str, float]] = []
        for (page_a, sh_a), (page_b, sh_b) in combinations(candidates, 2):
            similarity = _jaccard(sh_a, sh_b)
            if similarity > _NEAR_DUP_THRESHOLD:
                pairs.append((page_a.get("url", ""), page_b.get("url", ""), similarity))

        if not pairs:
            return []

        flagged_urls: list[str] = []
        for url_a, url_b, _ in pairs:
            flagged_urls.extend([url_a, url_b])
        affected_urls, truncated = _dedup_urls(flagged_urls)

        evidence = [
            Evidence(
                description=(
                    f"{url_a} and {url_b} share ~{similarity:.0%} of their {_SHINGLE_K}-word "
                    "shingles (heuristic near-duplicate)."
                ),
                raw_data={"url_a": url_a, "url_b": url_b, "jaccard": round(similarity, 3)},
            )
            for url_a, url_b, similarity in sorted(pairs, key=lambda x: x[2], reverse=True)[:15]
        ]
        if truncated or truncated_input:
            note = (
                f"{len(pairs)} near-duplicate pair(s) were found; affected-URL list truncated "
                f"to {_MAX_AFFECTED_URLS}."
            )
            if truncated_input:
                note += (
                    f" Additionally, near-duplicate comparison was capped at the first "
                    f"{_NEAR_DUP_MAX_PAGES} eligible pages to bound the pairwise cost, so some "
                    "duplicates beyond that set may not appear."
                )
            evidence.append(Evidence(description=note))

        return [
            Issue(
                rule_id="content_quality.near_duplicate_body",
                category="Content Quality",
                title="Near-duplicate page bodies (heuristic)",
                description=(
                    f"{len(pairs)} page pair(s) have body text more than "
                    f"{_NEAR_DUP_THRESHOLD:.0%} similar by {_SHINGLE_K}-word shingle Jaccard "
                    "similarity. This is a heuristic textual-overlap measure, not proof of "
                    "duplication — templated boilerplate or shared intros can inflate it, so "
                    "confirm before consolidating."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.MEDIUM,
                business_impact=(
                    "Multiple pages saying nearly the same thing splits visitor attention and "
                    "internal linking across redundant URLs instead of one authoritative page."
                ),
                seo_impact=(
                    "Highly similar bodies compete with each other for the same queries and "
                    "dilute ranking signals; search engines may pick a different version to "
                    "show than the one you intend, or suppress the rest."
                ),
                confidence_score=0.6,
                implementation_guidance=(
                    "Consolidate genuinely redundant pages into a single canonical page and "
                    "301-redirect the others, or differentiate each page's content to serve a "
                    "distinct intent."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- readability -------------------------------------------------------

    def _check_readability(self, pages: list[dict]) -> list[Issue]:
        if textstat is None:
            # Dependency unavailable — skip cleanly rather than crash the scan.
            return []

        offenders: list[tuple[dict, float]] = []
        for page in pages:
            text = (page.get("text_content") or "").strip()
            wc = _word_count(page)
            if not text or wc is None or wc < 100:
                # Flesch scores on tiny snippets are noise; only judge real bodies.
                continue
            try:
                score = float(textstat.flesch_reading_ease(text))
            except (ValueError, ZeroDivisionError, TypeError):
                continue
            if score < _FLESCH_HARD_FLOOR:
                offenders.append((page, score))

        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p, _ in offenders])
        evidence = [
            Evidence(
                description=f"{p.get('url')} scores {score:.0f} on Flesch Reading Ease (below {_FLESCH_HARD_FLOOR:.0f} = 'very difficult').",
                raw_data={"flesch_reading_ease": round(score, 1)},
                source_url=p.get("url"),
            )
            for p, score in sorted(offenders, key=lambda x: x[1])[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="content_quality.low_readability",
                category="Content Quality",
                title="Hard-to-read content (heuristic readability proxy)",
                description=(
                    f"{len(offenders)} page(s) score below {_FLESCH_HARD_FLOOR:.0f} on the "
                    "Flesch Reading Ease scale, indicating dense, hard-to-read prose. Important "
                    "caveat: readability is a heuristic proxy for user experience, NOT a Google "
                    "ranking factor — the score is a writing-quality signal, and technical or "
                    "academic content may legitimately score low."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.LOW,
                business_impact=(
                    "Dense, hard-to-scan writing raises the effort required to understand the "
                    "page, which can increase bounce rate and reduce comprehension of key "
                    "messages for a general audience."
                ),
                seo_impact=(
                    "There is no direct readability ranking factor, but clearer content tends "
                    "to keep readers engaged and is easier for both people and AI answer "
                    "engines to extract and summarize accurately."
                ),
                confidence_score=0.5,
                implementation_guidance=(
                    "Where the audience is general, shorten sentences, prefer plain words, and "
                    "break dense paragraphs into lists or subsections. Leave deliberately "
                    "technical content as-is if its readers expect that register."
                ),
                google_doc_url="https://developers.google.com/search/docs/fundamentals/creating-helpful-content",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- freshness ---------------------------------------------------------

    def _check_freshness(self, pages: list[dict]) -> list[Issue]:
        offenders: list[tuple[dict, datetime, str]] = []
        for page in pages:
            dt, field_name = _content_date(page)
            if dt is None:
                # No parseable JSON-LD date -> we make no claim (conservative).
                continue
            age_days = (_NOW - dt).days
            if age_days > _STALE_AFTER_DAYS:
                offenders.append((page, dt, field_name))

        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p, _, _ in offenders])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')} declares {field_name}={dt.date().isoformat()} in its "
                    f"JSON-LD (~{(_NOW - dt).days} days ago)."
                ),
                raw_data={"field": field_name, "date": dt.date().isoformat()},
                source_url=p.get("url"),
            )
            for p, dt, field_name in sorted(offenders, key=lambda x: x[1])[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="content_quality.stale_content",
                category="Content Quality",
                title="Potentially stale content by structured-data date (heuristic)",
                description=(
                    f"{len(offenders)} page(s) carry a JSON-LD datePublished/dateModified older "
                    f"than {_STALE_AFTER_DAYS} days. This is a deliberately conservative "
                    "heuristic proxy: an old date does NOT prove the content is out of date — "
                    "evergreen pages are often correct without edits, and some sites simply "
                    "don't bump the date. Treat this as a prompt to review, not a defect."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.INFO,
                business_impact=(
                    "Content that is genuinely outdated can mislead visitors and erode trust, "
                    "and a visibly old 'last updated' date can lower confidence even when the "
                    "information is still accurate."
                ),
                seo_impact=(
                    "For queries where freshness matters, content that has not been reviewed in "
                    "years may lose ground to more recently updated competitors; where "
                    "freshness does not matter, this signal is safely ignorable."
                ),
                confidence_score=0.4,
                implementation_guidance=(
                    "Review each flagged page: refresh anything genuinely outdated and update "
                    "its dateModified, or confirm the content is still accurate and leave it. "
                    "Do not bump dates without a real content review."
                ),
                google_doc_url="https://developers.google.com/search/docs/fundamentals/creating-helpful-content",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]


# -- shared helpers --------------------------------------------------------


def _word_count(page: dict) -> int | None:
    wc = page.get("word_count")
    if isinstance(wc, int):
        return wc
    text = page.get("text_content")
    if isinstance(text, str) and text.strip():
        return len(text.split())
    return None


def _shingles(text: str, k: int) -> frozenset[int]:
    tokens = re.findall(r"\w+", text.lower())
    if len(tokens) < k:
        return frozenset({hash(tuple(tokens))}) if tokens else frozenset()
    return frozenset(hash(tuple(tokens[i : i + k])) for i in range(len(tokens) - k + 1))


def _jaccard(a: frozenset[int], b: frozenset[int]) -> float:
    if not a or not b:
        return 0.0
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def _content_date(page: dict) -> tuple[datetime | None, str]:
    """Return the most relevant JSON-LD content date and which field it came
    from (prefer dateModified over datePublished), or (None, "") if absent.
    """
    best: datetime | None = None
    best_field = ""
    for node in _jsonld_nodes(page):
        for field_name in ("dateModified", "datePublished"):
            raw = node.get(field_name)
            dt = _parse_date(raw)
            if dt is None:
                continue
            # Prefer dateModified; between same field keep the most recent.
            if best is None or (field_name == "dateModified" and best_field != "dateModified") \
                    or (field_name == best_field and dt > best):
                best, best_field = dt, field_name
    return best, best_field


def _parse_date(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    # extruct sometimes yields a single-element list serialized oddly; guard basic ISO.
    candidate = raw.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(candidate)
    except ValueError:
        # Fall back to a leading date component (YYYY-MM-DD).
        match = re.match(r"(\d{4}-\d{2}-\d{2})", raw)
        if not match:
            return None
        try:
            dt = datetime.fromisoformat(match.group(1))
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _jsonld_nodes(page: dict) -> list[dict]:
    """Flatten JSON-LD items (including @graph children) from structured_data."""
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
