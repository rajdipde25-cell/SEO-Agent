"""Site-wide duplicate / near-duplicate content audit (drop-in plugin).

This lives in `audits/plugins/` — the drop-in directory for custom checks
that `PluginRegistry.discover()` reaches via `pkgutil.walk_packages`. It is a
dedicated, deeper pass than the light near-duplicate scan in
`content_quality`, focused specifically on site-wide duplication:

- Exact duplicate bodies: identical normalized `text_content` hash across
  different URLs (deterministic, confidence 0.9).
- Near-duplicate clusters: k-shingle Jaccard over `text_content` above a
  threshold, grouped into clusters (heuristic, confidence ~0.6).
- Duplicate title+meta combos: identical (title, meta_description) pairs that
  point to canonicalization gaps (deterministic on the match; confidence 0.85
  because "gap" depends on canonical intent).
- Parameter/URL variations serving identical content: same path, differing
  query string, identical body hash (deterministic, confidence 0.9).

Throughout, the `canonical` field is cross-referenced: when every URL in a
duplicate group already declares the SAME canonical target, the duplication is
likely intentional/handled, so that is stated in the evidence and the severity
is softened rather than reported as an unqualified defect.
"""

from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from itertools import combinations
from urllib.parse import urlparse, urlunparse

from app.audits.base import AuditPlugin, Evidence, Issue, ScanContext, register_plugin
from app.core.enums import Severity

_MAX_AFFECTED_URLS = 200

_SHINGLE_K = 5
_NEAR_DUP_THRESHOLD = 0.8
_NEAR_DUP_MAX_PAGES = 150
_MIN_WORDS_FOR_DUP = 50

_MANUAL_GUIDANCE = {
    "manual": (
        "Pick one canonical URL for each duplicated body, 301-redirect or "
        "rel=canonical the variants to it, and ensure internal links point at "
        "the chosen version."
    )
}


@register_plugin
class DuplicateContentAuditPlugin(AuditPlugin):
    plugin_id = "duplicate_content"
    display_name = "Duplicate Content"

    def run(self, context: ScanContext) -> list[Issue]:
        pages = [p for p in (context.pages or []) if _status_class(p.get("status_code")) == 2]
        issues: list[Issue] = []

        issues.extend(self._check_exact_duplicates(pages))
        issues.extend(self._check_near_duplicate_clusters(pages))
        issues.extend(self._check_title_meta_combos(pages))
        issues.extend(self._check_parameter_variations(pages))

        return issues

    # -- exact duplicate bodies -------------------------------------------

    def _check_exact_duplicates(self, pages: list[dict]) -> list[Issue]:
        by_hash: dict[str, list[dict]] = defaultdict(list)
        for page in pages:
            norm = _normalized_text(page)
            if norm is None:
                continue
            by_hash[_hash(norm)].append(page)

        groups = [group for group in by_hash.values() if len(group) > 1]
        if not groups:
            return []

        all_urls = [p.get("url", "") for group in groups for p in group]
        affected_urls, truncated = _dedup_urls(all_urls)

        evidence: list[Evidence] = []
        for group in sorted(groups, key=len, reverse=True)[:10]:
            urls = [p.get("url", "") for p in group]
            canon_note = _canonical_note(group)
            evidence.append(
                Evidence(
                    description=(
                        f"{len(group)} URLs share byte-for-byte identical body text: "
                        + ", ".join(urls[:5])
                        + ("..." if len(urls) > 5 else "")
                        + canon_note
                    ),
                    raw_data={"urls": urls, "canonicals": [p.get("canonical") for p in group]},
                )
            )
        if truncated or len(groups) > 10:
            evidence.append(_truncation_note(len(all_urls)))

        all_canonicalized = all(_group_shares_canonical(g) for g in groups)
        severity = Severity.LOW if all_canonicalized else Severity.HIGH

        return [
            Issue(
                rule_id="duplicate_content.exact_duplicate_body",
                category="Duplicate Content",
                title="Identical page bodies across multiple URLs",
                description=(
                    f"{len(groups)} group(s) of URLs serve byte-for-byte identical body text. "
                    "This is a deterministic content-hash match. Where a group already shares a "
                    "single canonical target, the duplication is likely intentional and handled "
                    "(noted per group in the evidence); where it does not, the duplicate URLs "
                    "compete with each other."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=severity,
                business_impact=(
                    "Identical pages on multiple URLs scatter traffic, links, and analytics "
                    "across redundant addresses instead of concentrating them on one page, and "
                    "can expose visitors to inconsistent URLs for the same thing."
                ),
                seo_impact=(
                    "Search engines must choose one URL to index among identical duplicates and "
                    "may pick a version you don't intend; unmanaged duplication also wastes "
                    "crawl budget and splits link equity."
                ),
                confidence_score=0.9,
                implementation_guidance=(
                    "Choose one canonical URL per duplicated body and consolidate: 301-redirect "
                    "the extras where possible, or add a rel=canonical to the preferred URL "
                    "where the duplicates must remain reachable."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- near-duplicate clusters ------------------------------------------

    def _check_near_duplicate_clusters(self, pages: list[dict]) -> list[Issue]:
        # Exclude exact-dup collisions from the near-dup pass: one hash per body,
        # so near-dup focuses on *similar but not identical* pages.
        seen_hashes: set[str] = set()
        candidates: list[tuple[dict, frozenset[int]]] = []
        for page in pages:
            norm = _normalized_text(page)
            if norm is None:
                continue
            h = _hash(norm)
            if h in seen_hashes:
                continue
            seen_hashes.add(h)
            wc = _word_count(page)
            if wc is None or wc < _MIN_WORDS_FOR_DUP:
                continue
            shingles = _shingles(norm, _SHINGLE_K)
            if shingles:
                candidates.append((page, shingles))

        truncated_input = len(candidates) > _NEAR_DUP_MAX_PAGES
        candidates = candidates[:_NEAR_DUP_MAX_PAGES]
        if len(candidates) < 2:
            return []

        # Union-Find to group near-duplicate pages into clusters.
        parent = list(range(len(candidates)))

        def find(i: int) -> int:
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        def union(i: int, j: int) -> None:
            parent[find(i)] = find(j)

        max_pair_similarity: dict[tuple[int, int], float] = {}
        for (idx_a, (_, sh_a)), (idx_b, (_, sh_b)) in combinations(enumerate(candidates), 2):
            similarity = _jaccard(sh_a, sh_b)
            if similarity > _NEAR_DUP_THRESHOLD:
                union(idx_a, idx_b)
                max_pair_similarity[(idx_a, idx_b)] = similarity

        if not max_pair_similarity:
            return []

        clusters: dict[int, list[int]] = defaultdict(list)
        for i in range(len(candidates)):
            clusters[find(i)].append(i)
        real_clusters = [members for members in clusters.values() if len(members) > 1]
        if not real_clusters:
            return []

        all_urls = [candidates[i][0].get("url", "") for c in real_clusters for i in c]
        affected_urls, truncated = _dedup_urls(all_urls)

        evidence: list[Evidence] = []
        for members in sorted(real_clusters, key=len, reverse=True)[:10]:
            group_pages = [candidates[i][0] for i in members]
            urls = [p.get("url", "") for p in group_pages]
            evidence.append(
                Evidence(
                    description=(
                        f"Cluster of {len(urls)} near-duplicate pages (>{_NEAR_DUP_THRESHOLD:.0%} "
                        "shingle overlap): "
                        + ", ".join(urls[:5])
                        + ("..." if len(urls) > 5 else "")
                        + _canonical_note(group_pages)
                    ),
                    raw_data={"urls": urls},
                )
            )
        if truncated or truncated_input or len(real_clusters) > 10:
            note = f"{len(all_urls)} affected URL(s); list truncated to {_MAX_AFFECTED_URLS}."
            if truncated_input:
                note += (
                    f" Near-duplicate comparison was capped at the first {_NEAR_DUP_MAX_PAGES} "
                    "eligible pages to bound pairwise cost."
                )
            evidence.append(Evidence(description=note))

        return [
            Issue(
                rule_id="duplicate_content.near_duplicate_cluster",
                category="Duplicate Content",
                title="Clusters of near-duplicate pages (heuristic)",
                description=(
                    f"{len(real_clusters)} cluster(s) of pages are more than "
                    f"{_NEAR_DUP_THRESHOLD:.0%} similar by {_SHINGLE_K}-word shingle Jaccard "
                    "similarity without being identical. This is a heuristic overlap measure — "
                    "shared boilerplate, templates, or thin variations can inflate it — so "
                    "confirm each cluster before consolidating."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.MEDIUM,
                business_impact=(
                    "Groups of nearly-identical pages (e.g. lightly-varied location or product "
                    "pages) dilute the site's perceived value and make it harder for visitors to "
                    "find the one genuinely relevant page."
                ),
                seo_impact=(
                    "Near-duplicate clusters compete for the same queries and can trigger "
                    "filtering, where search engines show only one and suppress the rest, "
                    "wasting the effort spent on the others."
                ),
                confidence_score=0.6,
                implementation_guidance=(
                    "For each cluster, either meaningfully differentiate the pages so each "
                    "serves a distinct intent, or consolidate them into one stronger page and "
                    "redirect the rest."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- duplicate title+meta combos --------------------------------------

    def _check_title_meta_combos(self, pages: list[dict]) -> list[Issue]:
        by_combo: dict[tuple[str, str], list[dict]] = defaultdict(list)
        for page in pages:
            title = (page.get("title") or "").strip().lower()
            meta = (page.get("meta_description") or "").strip().lower()
            if title and meta:
                by_combo[(title, meta)].append(page)

        # Only groups NOT already resolved by a shared canonical are gaps.
        gaps = [
            group for group in by_combo.values()
            if len(group) > 1 and not _group_shares_canonical(group)
        ]
        if not gaps:
            return []

        all_urls = [p.get("url", "") for group in gaps for p in group]
        affected_urls, truncated = _dedup_urls(all_urls)

        evidence: list[Evidence] = []
        for group in sorted(gaps, key=len, reverse=True)[:10]:
            urls = [p.get("url", "") for p in group]
            evidence.append(
                Evidence(
                    description=(
                        f"{len(urls)} URLs share the same title AND meta description but do not "
                        "share a canonical target: "
                        + ", ".join(urls[:5])
                        + ("..." if len(urls) > 5 else "")
                    ),
                    raw_data={
                        "title": group[0].get("title"),
                        "urls": urls,
                        "canonicals": [p.get("canonical") for p in group],
                    },
                )
            )
        if truncated or len(gaps) > 10:
            evidence.append(_truncation_note(len(all_urls)))

        return [
            Issue(
                rule_id="duplicate_content.title_meta_canonicalization_gap",
                category="Duplicate Content",
                title="Identical title + meta description without canonicalization",
                description=(
                    f"{len(gaps)} group(s) of URLs share an identical title and meta description "
                    "yet do not resolve to a common canonical URL. The identical-pair match is "
                    "deterministic; the 'gap' is that nothing is telling search engines these "
                    "are the same page. (Duplicate titles/metas on their own are reported by the "
                    "on-page plugin — this check specifically flags the missing canonical link.)"
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=Severity.MEDIUM,
                business_impact=(
                    "Pages presenting identically in search results with no canonical to unify "
                    "them compete for the same clicks and split their performance across "
                    "duplicate listings."
                ),
                seo_impact=(
                    "Matching title+meta with no shared canonical is a classic duplicate-URL "
                    "signal (often parameters or path variants); without canonicalization, "
                    "search engines must guess which to index and may split ranking signals."
                ),
                confidence_score=0.85,
                implementation_guidance=(
                    "Decide the preferred URL for each duplicated set and add a rel=canonical "
                    "from the variants to it (or 301-redirect them), so the identical pages "
                    "consolidate onto one indexable version."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]

    # -- parameter / URL variations ---------------------------------------

    def _check_parameter_variations(self, pages: list[dict]) -> list[Issue]:
        # Group pages by (path-only URL, body hash). If two URLs share the same
        # path and identical content but differ in query string, they are
        # parameter variations serving the same content.
        by_key: dict[tuple[str, str], list[dict]] = defaultdict(list)
        for page in pages:
            norm = _normalized_text(page)
            url = page.get("url") or ""
            if norm is None or not url:
                continue
            parsed = urlparse(url)
            if not parsed.query:
                # Only variants carrying a query string are "parameter variations".
                # Still index the base so a bare path can anchor a group.
                pass
            path_key = urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", "", ""))
            by_key[(path_key, _hash(norm))].append(page)

        offenders = [
            group for group in by_key.values()
            if len(group) > 1 and len({p.get("url") for p in group}) > 1
            and any(urlparse(p.get("url") or "").query for p in group)
        ]
        if not offenders:
            return []

        all_urls = [p.get("url", "") for group in offenders for p in group]
        affected_urls, truncated = _dedup_urls(all_urls)

        evidence: list[Evidence] = []
        for group in sorted(offenders, key=len, reverse=True)[:10]:
            urls = [p.get("url", "") for p in group]
            evidence.append(
                Evidence(
                    description=(
                        f"{len(urls)} URL variations of the same path serve identical content: "
                        + ", ".join(urls[:5])
                        + ("..." if len(urls) > 5 else "")
                        + _canonical_note(group)
                    ),
                    raw_data={"urls": urls},
                )
            )
        if truncated or len(offenders) > 10:
            evidence.append(_truncation_note(len(all_urls)))

        all_canonicalized = all(_group_shares_canonical(g) for g in offenders)
        severity = Severity.LOW if all_canonicalized else Severity.MEDIUM

        return [
            Issue(
                rule_id="duplicate_content.parameter_variations",
                category="Duplicate Content",
                title="URL parameter variations serving identical content",
                description=(
                    f"{len(offenders)} set(s) of URLs share the same path but different query "
                    "strings while serving byte-for-byte identical content (e.g. tracking, "
                    "sort, or session parameters). Deterministic content-hash match. Where a set "
                    "already shares a canonical target the duplication is handled (noted in the "
                    "evidence); otherwise these inflate the crawlable URL space."
                ),
                evidence=evidence,
                affected_urls=affected_urls,
                severity=severity,
                business_impact=(
                    "Parameterized copies of the same page fragment analytics, can be shared/"
                    "linked inconsistently, and make reporting on 'the page' harder because the "
                    "same content lives at many addresses."
                ),
                seo_impact=(
                    "Query-parameter duplicates are a leading cause of index bloat and wasted "
                    "crawl budget; without canonicalization search engines may index multiple "
                    "parameterized copies of one page."
                ),
                confidence_score=0.9,
                implementation_guidance=(
                    "Add a self-referencing rel=canonical to the clean (parameter-free) URL on "
                    "each variant, avoid linking to parameterized versions internally, and strip "
                    "or consolidate unnecessary parameters at the application/CDN level."
                ),
                google_doc_url="https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls",
                tech_stack_guidance=_MANUAL_GUIDANCE,
            )
        ]


# -- helpers ---------------------------------------------------------------


def _word_count(page: dict) -> int | None:
    wc = page.get("word_count")
    if isinstance(wc, int):
        return wc
    text = page.get("text_content")
    if isinstance(text, str) and text.strip():
        return len(text.split())
    return None


def _normalized_text(page: dict) -> str | None:
    text = page.get("text_content")
    if not isinstance(text, str):
        return None
    normalized = re.sub(r"\s+", " ", text).strip().lower()
    return normalized or None


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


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


def _group_shares_canonical(group: list[dict]) -> bool:
    """True if every page in the group declares the SAME non-empty canonical."""
    canonicals = {(p.get("canonical") or "").strip() for p in group}
    return len(canonicals) == 1 and "" not in canonicals


def _canonical_note(group: list[dict]) -> str:
    if _group_shares_canonical(group):
        target = (group[0].get("canonical") or "").strip()
        return f" (all already declare canonical -> {target}, so this is likely intentional)."
    if any((p.get("canonical") or "").strip() for p in group):
        return " (some, but not all, declare a canonical — canonicalization is inconsistent)."
    return " (none declare a canonical)."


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
