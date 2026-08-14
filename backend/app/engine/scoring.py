"""Transparent, versioned scoring.

Design goals (per platform requirements): every score must be explainable and
reproducible. No black-box weighting — each CategoryScore carries a full
`scoring_breakdown` showing exactly which issues deducted how many points.

Formula (SCORING_VERSION below):
    category_score = max(0, 100 - sum(deduction(issue) for issue in category))
    deduction(issue) = SEVERITY_WEIGHT[severity]
                       * issue.confidence_score           # heuristics hurt less
                       * url_factor(len(affected_urls))    # breadth, capped
    url_factor(n) = 1 + min(URL_FACTOR_CAP, log2(n)) * URL_FACTOR_SCALE

Composite scores (Overall Health, and the named scores the dashboard shows)
are weighted averages of the relevant category scores; the mapping and weights
are declared in COMPOSITE_SCORES and included in each composite's breakdown.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from app.core.enums import Severity

SCORING_VERSION = "1.0.0"

SEVERITY_WEIGHT: dict[Severity, float] = {
    Severity.CRITICAL: 18.0,
    Severity.HIGH: 10.0,
    Severity.MEDIUM: 6.0,
    Severity.LOW: 3.5,
    Severity.INFO: 1.0,
}

URL_FACTOR_CAP = 4.0      # log2 cap -> at most ~16x breadth counted
URL_FACTOR_SCALE = 0.25   # each doubling of affected URLs adds 25% to the hit


@dataclass
class ScoredIssue:
    """Minimal issue view scoring needs — decouples scoring from the ORM/dataclass."""

    rule_id: str
    category: str
    severity: Severity
    confidence_score: float
    affected_url_count: int


@dataclass
class CategoryScoreResult:
    category: str
    score: float
    max_score: float = 100.0
    scoring_breakdown: dict = field(default_factory=dict)


def _url_factor(n: int) -> float:
    if n <= 1:
        return 1.0
    return 1.0 + min(URL_FACTOR_CAP, math.log2(n)) * URL_FACTOR_SCALE


def deduction_for(issue: ScoredIssue) -> float:
    weight = SEVERITY_WEIGHT.get(issue.severity, 1.0)
    return weight * issue.confidence_score * _url_factor(max(1, issue.affected_url_count))


def score_category(category: str, issues: list[ScoredIssue]) -> CategoryScoreResult:
    """Score a single category from its issues, with a fully transparent breakdown."""
    deductions: list[dict] = []
    total = 0.0
    for issue in issues:
        d = round(deduction_for(issue), 3)
        total += d
        deductions.append(
            {
                "rule_id": issue.rule_id,
                "severity": issue.severity.value,
                "confidence": issue.confidence_score,
                "affected_urls": issue.affected_url_count,
                "deduction": d,
            }
        )
    score = max(0.0, 100.0 - total)
    return CategoryScoreResult(
        category=category,
        score=round(score, 2),
        scoring_breakdown={
            "version": SCORING_VERSION,
            "starting_score": 100.0,
            "total_deduction": round(total, 3),
            "issue_count": len(issues),
            "deductions": deductions,
        },
    )


def score_all_categories(
    issues: list[ScoredIssue], known_categories: list[str] | None = None
) -> list[CategoryScoreResult]:
    """Score every category that has issues, plus every category in
    `known_categories` that has none — a category that ran clean must still
    show up (scoring 100/100) so `compute_composite_scores` counts it rather
    than silently renormalizing weights over only the dirty categories.
    """
    by_cat: dict[str, list[ScoredIssue]] = {}
    for issue in issues:
        by_cat.setdefault(issue.category, []).append(issue)
    all_categories = set(by_cat) | set(known_categories or [])
    return [score_category(cat, by_cat.get(cat, [])) for cat in sorted(all_categories)]


# --- Composite / named scores shown on the dashboard -------------------------
# Maps a display score -> the category plugin_ids that feed it and their weights.
# Categories absent from a given scan are simply skipped and the remaining
# weights renormalized, so a partial scan still yields a meaningful composite.
COMPOSITE_SCORES: dict[str, dict[str, float]] = {
    "overall_health": {  # every category contributes; equal-ish, tech-heavy
        "technical_seo": 1.5,
        "onpage_seo": 1.2,
        "content_quality": 1.0,
        "search_essentials": 1.3,
        "core_web_vitals": 1.3,
        "performance": 1.0,
        "mobile_usability": 1.0,
        "accessibility": 0.9,
        "security": 1.1,
        "schema_validation": 0.8,
        "internal_linking": 0.8,
        "eeat": 0.7,
        "geo_ai_search": 0.7,
        "image_seo": 0.6,
        "duplicate_content": 0.7,
        "crawl_budget": 0.6,
        "international_seo": 0.5,
        "local_seo": 0.5,
        "social_preview": 0.5,
        "js_rendering": 0.7,
    },
    "technical_seo_score": {"technical_seo": 1.0, "crawl_budget": 0.5, "js_rendering": 0.5},
    "content_score": {"content_quality": 1.0, "onpage_seo": 0.7, "duplicate_content": 0.6},
    "google_compliance_score": {"search_essentials": 1.0, "schema_validation": 0.5},
    "geo_readiness_score": {"geo_ai_search": 1.0},
    "accessibility_score": {"accessibility": 1.0},
    "security_score": {"security": 1.0},
    "performance_score": {"performance": 1.0, "core_web_vitals": 1.0},
    "eeat_score": {"eeat": 1.0},
}


CATEGORY_NAME_MAPPING = {
    "Technical SEO": "technical_seo",
    "On-Page SEO": "onpage_seo",
    "Content Quality": "content_quality",
    "Search Essentials": "search_essentials",
    "Core Web Vitals": "core_web_vitals",
    "Performance": "performance",
    "Mobile Usability": "mobile_usability",
    "Accessibility": "accessibility",
    "Security": "security",
    "Schema Validation": "schema_validation",
    "Internal Linking": "internal_linking",
    "E-E-A-T": "eeat",
    "E-E-A-T Signals": "eeat",
    "GEO / AI Search Readiness": "geo_ai_search",
    "Image SEO": "image_seo",
    "Duplicate Content": "duplicate_content",
    "Crawl Budget": "crawl_budget",
    "International SEO": "international_seo",
    "Local SEO": "local_seo",
    "Social Preview": "social_preview",
    "JS Rendering": "js_rendering",
    "Google Search Essentials Compliance": "search_essentials",
}


def normalize_category(category_name: str) -> str:
    if category_name in CATEGORY_NAME_MAPPING:
        return CATEGORY_NAME_MAPPING[category_name]
    cleaned = category_name.lower().replace("/", " ").replace("-", " ")
    tokens = [t for t in cleaned.split() if t]
    joined = "_".join(tokens)
    if joined == "on_page_seo":
        return "onpage_seo"
    return joined


def compute_composite_scores(
    category_results: list[CategoryScoreResult],
) -> list[CategoryScoreResult]:
    scores_by_cat = {normalize_category(r.category): r.score for r in category_results}
    composites: list[CategoryScoreResult] = []
    for name, weights in COMPOSITE_SCORES.items():
        present = {c: w for c, w in weights.items() if c in scores_by_cat}
        if not present:
            continue
        total_w = sum(present.values())
        weighted = sum(scores_by_cat[c] * w for c, w in present.items()) / total_w
        composites.append(
            CategoryScoreResult(
                category=name,
                score=round(weighted, 2),
                scoring_breakdown={
                    "version": SCORING_VERSION,
                    "type": "composite",
                    "components": {
                        c: {"score": scores_by_cat[c], "weight": w, "normalized_weight": round(w / total_w, 3)}
                        for c, w in present.items()
                    },
                },
            )
        )
    return composites
