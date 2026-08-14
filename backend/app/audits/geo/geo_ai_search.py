"""GEO / AI Search Readiness audit plugin.

GEO (Generative Engine Optimization) here means: how ready a page's content
and markup are to be *cited* by generative answer engines — ChatGPT, Google
AI Overviews, Perplexity, Claude, and similar.

There is NO official, published specification for "GEO compliance" from any
AI product. Every check below is therefore a heuristic readiness signal based
on published best practices for LLM answer engines (clear structure, explicit
answers, extractable chunks, unambiguous entities, machine-readable schema),
NOT a certified compliance check against any AI product. Accordingly, every
Issue is capped at confidence <= 0.55 and frames itself that way.

Checks:
- Missing FAQPage / HowTo / Article schema on content pages.
- Poor answer-first structure (opening runs long/meandering instead of a
  short declarative answer).
- Low heading density / long unstructured text blocks (RAG chunkability).
- Entity clarity via lightweight string matching between title/H1 terms and
  the structured-data name/headline (no spaCy/NER — deliberately kept to
  plain token overlap, which is all the requirements call for).

Note on llms.txt: a well-known emerging GEO convention is a site-root
`/llms.txt` file. `PageRecord`/`ScanContext` do not carry the fetched
`/llms.txt` body or a flag for its presence anywhere this plugin can read, so
rather than fabricate an out-of-band fetch (which would risk reporting on a
request made under different conditions than the crawl), the llms.txt check is
skipped cleanly. Add an `llms_txt` field to the crawler + PageRecord first to
enable it.
"""

from __future__ import annotations

import re

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.core.enums import Severity

_MAX_AFFECTED_URLS = 200

_CONTENT_MIN_WORDS = 250
_ANSWER_ENGINE_SCHEMA = {"faqpage", "howto", "article", "newsarticle", "blogposting", "qapage"}

# Answer-first heuristic: the first sentence of the body should read like a
# short, declarative answer. Well past ~45 words it is likely a meandering
# lead-in rather than a direct answer.
_ANSWER_SENTENCE_MAX_WORDS = 45

# Chunkability heuristic: characters of body text per heading. A very high
# ratio means long walls of text with few sub-headings to chunk on for RAG.
_CHARS_PER_HEADING_MAX = 2500

_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "of", "to", "in", "on", "for", "with",
    "your", "you", "our", "we", "is", "are", "how", "what", "why", "best", "guide",
    "top", "this", "that", "at", "by", "from", "as", "it", "its",
}

_MANUAL_GUIDANCE = {
    "manual": (
        "Edit the page content and template to add answer-engine-friendly "
        "structure: a concise lead answer, frequent descriptive sub-headings, "
        "and relevant FAQ/HowTo/Article schema."
    )
}


@register_plugin
class GeoAISearchAuditPlugin(AuditPlugin):
    plugin_id = "geo_ai_search"
    display_name = "GEO / AI Search Readiness"

    def run(self, context: ScanContext) -> list[Issue]:
        pages = [p for p in (context.pages or []) if _status_class(p.get("status_code")) == 2]
        content_pages = [p for p in pages if _word_count(p) >= _CONTENT_MIN_WORDS]
        issues: list[Issue] = []

        issues.extend(self._check_answer_engine_schema(content_pages))
        issues.extend(self._check_answer_first(content_pages))
        issues.extend(self._check_chunkability(content_pages))
        issues.extend(self._check_entity_clarity(content_pages))
        # llms.txt check intentionally omitted — see module docstring.

        return issues

    # -- answer-engine schema ---------------------------------------------

    def _check_answer_engine_schema(self, content_pages: list[dict]) -> list[Issue]:
        offenders = [
            p for p in content_pages
            if not (_schema_types(p) & _ANSWER_ENGINE_SCHEMA)
        ]
        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')} (~{_word_count(p)} words) declares no FAQPage/HowTo/Article-"
                    "family schema; detected types: "
                    + (", ".join(sorted(_schema_types(p))) or "none")
                    + "."
                ),
                raw_data={"schema_types": sorted(_schema_types(p))},
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="geo_ai_search.missing_answer_schema",
                category="GEO / AI Search Readiness",
                title="Content pages lacking answer-engine schema (heuristic readiness signal)",
                description=(
                    f"{len(offenders)} content page(s) carry none of the Article/FAQPage/HowTo-"
                    "family structured-data types that help answer engines identify and quote "
                    "content. This is a heuristic readiness signal based on published best "
                    "practices for LLM answer engines, not a certified compliance check against "
                    "any AI product — schema helps but is neither required nor sufficient for "
                    "being cited."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.LOW,
                business_impact=(
                    "Pages that generative engines can confidently parse and attribute are more "
                    "likely to be surfaced and cited, sending qualified referral traffic and "
                    "brand visibility from AI answers."
                ),
                seo_impact=(
                    "Article/FAQ/HowTo markup gives both classic rich results and AI answer "
                    "engines explicit, machine-readable structure to extract; without it, "
                    "engines must infer structure from raw HTML, reducing citation likelihood."
                ),
                confidence_score=0.5,
                implementation_guidance=(
                    "Add the schema type that matches each page's real content (Article for "
                    "editorial, FAQPage for genuine Q&A, HowTo for step-by-step guides) with "
                    "accurate fields. Only mark up content that actually appears on the page."
                ),
                google_doc_url="https://developers.google.com/search/docs/appearance/structured-data/search-gallery",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- answer-first structure -------------------------------------------

    def _check_answer_first(self, content_pages: list[dict]) -> list[Issue]:
        offenders: list[tuple[dict, int]] = []
        for page in content_pages:
            first_sentence = _first_sentence(page.get("text_content") or "")
            if first_sentence is None:
                continue
            words = len(first_sentence.split())
            if words > _ANSWER_SENTENCE_MAX_WORDS:
                offenders.append((page, words))

        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p, _ in offenders])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')} opens with a {words}-word sentence before its first full "
                    "stop, rather than a short declarative answer."
                ),
                snippet=(_first_sentence(p.get("text_content") or "") or "")[:300],
                source_url=p.get("url"),
            )
            for p, words in sorted(offenders, key=lambda x: x[1], reverse=True)[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="geo_ai_search.weak_answer_first_structure",
                category="GEO / AI Search Readiness",
                title="Content that doesn't lead with a direct answer (heuristic readiness signal)",
                description=(
                    f"{len(offenders)} content page(s) open with a long, meandering first "
                    f"sentence (over {_ANSWER_SENTENCE_MAX_WORDS} words) instead of a short, "
                    "declarative answer up top. This is a heuristic readiness signal based on "
                    "published best practices for LLM answer engines, not a certified compliance "
                    "check against any AI product — and because PageRecord has no paragraph-DOM, "
                    "it approximates the opening from the leading sentence of extracted body "
                    "text, so it can misjudge pages with an unusual intro."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.INFO,
                business_impact=(
                    "A crisp answer in the opening lines helps both hurried readers and AI "
                    "engines grasp the page's point immediately, improving engagement and the "
                    "odds of being quoted."
                ),
                seo_impact=(
                    "Answer engines favor passages that state a clear, self-contained answer "
                    "early; burying it under a long wind-up makes the page harder to extract a "
                    "quotable snippet from."
                ),
                confidence_score=0.45,
                implementation_guidance=(
                    "Open each key page with a concise, direct answer (one or two short "
                    "sentences) to the question it targets, then expand with detail below."
                ),
                google_doc_url=None,
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- chunkability ------------------------------------------------------

    def _check_chunkability(self, content_pages: list[dict]) -> list[Issue]:
        offenders: list[tuple[dict, int, int]] = []
        for page in content_pages:
            text = page.get("text_content") or ""
            char_len = len(text)
            headings = [h for h in (page.get("headings") or []) if isinstance(h, dict)]
            heading_count = len(headings)
            # Guard against divide-by-zero: 0 headings -> use 1 as denominator,
            # which also correctly flags large bodies with no sub-headings at all.
            chars_per_heading = char_len // max(heading_count, 1)
            if char_len >= _CONTENT_MIN_WORDS * 4 and chars_per_heading > _CHARS_PER_HEADING_MAX:
                offenders.append((page, chars_per_heading, heading_count))

        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p, _, _ in offenders])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')} has {heading_count} heading(s) across ~{_word_count(p)} "
                    f"words (~{cph} characters of text per heading)."
                ),
                raw_data={"headings": heading_count, "chars_per_heading": cph},
                source_url=p.get("url"),
            )
            for p, cph, heading_count in sorted(offenders, key=lambda x: x[1], reverse=True)[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="geo_ai_search.low_chunkability",
                category="GEO / AI Search Readiness",
                title="Long text blocks with few headings (heuristic readiness signal)",
                description=(
                    f"{len(offenders)} content page(s) present long runs of text with very few "
                    f"sub-headings (over {_CHARS_PER_HEADING_MAX} characters per heading). This "
                    "is a heuristic readiness signal based on published best practices for LLM "
                    "answer engines, not a certified compliance check against any AI product: "
                    "retrieval-augmented systems chunk pages into passages, and frequent "
                    "descriptive headings create cleaner, more quotable chunks."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.LOW,
                business_impact=(
                    "Well-segmented content is easier for readers to scan and for AI engines to "
                    "quote a relevant passage from, increasing the chance the page is cited "
                    "rather than a competitor's clearer version."
                ),
                seo_impact=(
                    "Frequent, descriptive sub-headings give both search engines and RAG-based "
                    "answer engines clear passage boundaries and topical labels, improving "
                    "passage indexing and extractability."
                ),
                confidence_score=0.5,
                implementation_guidance=(
                    "Break long sections under descriptive H2/H3 sub-headings roughly every few "
                    "paragraphs, so each section covers one clear sub-topic that can stand alone "
                    "as a quotable chunk."
                ),
                google_doc_url=None,
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- entity clarity ----------------------------------------------------

    def _check_entity_clarity(self, content_pages: list[dict]) -> list[Issue]:
        offenders: list[dict] = []
        for page in content_pages:
            schema_terms = _schema_name_terms(page)
            if not schema_terms:
                # No name/headline to compare against -> cannot judge; skip.
                continue
            page_terms = _page_topic_terms(page)
            if not page_terms:
                continue
            # Do the page's own title/H1 terms recur in its schema name/headline?
            if not (page_terms & schema_terms):
                offenders.append(page)

        if not offenders:
            return []

        affected_urls, truncated = _dedup_urls([p.get("url", "") for p in offenders])
        evidence = [
            Evidence(
                description=(
                    f"{p.get('url')}: title/H1 terms share no overlap with the structured-data "
                    "name/headline."
                ),
                raw_data={
                    "page_terms": sorted(_page_topic_terms(p))[:15],
                    "schema_name_terms": sorted(_schema_name_terms(p))[:15],
                },
                source_url=p.get("url"),
            )
            for p in offenders[:20]
        ]
        if truncated:
            evidence.append(_truncation_note(len(offenders)))

        return [
            Issue(
                rule_id="geo_ai_search.entity_mismatch",
                category="GEO / AI Search Readiness",
                title="Structured-data name doesn't match the page's own topic terms (heuristic readiness signal)",
                description=(
                    f"{len(offenders)} content page(s) have a structured-data name/headline that "
                    "shares no significant terms with the page's own title/H1. This is a "
                    "heuristic readiness signal based on published best practices for LLM answer "
                    "engines, not a certified compliance check against any AI product: it uses "
                    "lightweight token overlap (no NER) and can flag legitimate paraphrases, so "
                    "confirm before changing markup."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.LOW,
                business_impact=(
                    "When a page's visible headline and its machine-readable name disagree, both "
                    "users and AI engines get mixed signals about what the page is actually "
                    "about, weakening topical clarity."
                ),
                seo_impact=(
                    "Consistent entity naming across the title, H1, and structured data helps "
                    "search and answer engines resolve the page to a clear topic/entity; a "
                    "mismatch muddies that signal and can reduce confident citation."
                ),
                confidence_score=0.4,
                implementation_guidance=(
                    "Align the structured-data name/headline with the page's actual title/H1 so "
                    "the visible topic and the marked-up entity name describe the same thing."
                ),
                google_doc_url="https://developers.google.com/search/docs/appearance/structured-data/article",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]


# -- helpers ---------------------------------------------------------------


def _word_count(page: dict) -> int:
    wc = page.get("word_count")
    if isinstance(wc, int):
        return wc
    text = page.get("text_content")
    return len(text.split()) if isinstance(text, str) else 0


def _first_sentence(text: str) -> str | None:
    stripped = text.strip()
    if not stripped:
        return None
    # Split on the first sentence-ending punctuation followed by whitespace.
    match = re.search(r"[.!?](\s|$)", stripped)
    if match:
        return stripped[: match.start() + 1].strip()
    return stripped  # no terminator found — treat the whole run as one sentence


def _tokenize(text: str) -> set[str]:
    return {
        tok for tok in re.findall(r"[a-z0-9]+", text.lower())
        if len(tok) > 2 and tok not in _STOPWORDS
    }


def _page_topic_terms(page: dict) -> set[str]:
    terms = _tokenize(page.get("title") or "")
    for h in page.get("headings") or []:
        if isinstance(h, dict) and h.get("level") == 1:
            terms |= _tokenize(h.get("text") or "")
    return terms


def _schema_name_terms(page: dict) -> set[str]:
    terms: set[str] = set()
    for node in _jsonld_nodes(page):
        for key in ("name", "headline"):
            value = node.get(key)
            if isinstance(value, str):
                terms |= _tokenize(value)
    return terms


def _schema_types(page: dict) -> set[str]:
    types: set[str] = set()
    for node in _jsonld_nodes(page):
        raw = node.get("@type") or node.get("type")
        if isinstance(raw, str):
            types.add(raw.split("/")[-1].split(":")[-1].lower())
        elif isinstance(raw, list):
            for item in raw:
                if isinstance(item, str):
                    types.add(item.split("/")[-1].split(":")[-1].lower())
    return types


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
