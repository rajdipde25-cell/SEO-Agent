"""Regression tests for the composite-scoring bug: clean categories (zero
issues) must still contribute a 100/100 score instead of being silently
dropped and having composite weights renormalized over only the dirty ones.
"""

from __future__ import annotations

from app.core.enums import Severity
from app.engine.scoring import (
    ScoredIssue,
    compute_composite_scores,
    score_all_categories,
)


def _issue(category: str, severity: Severity = Severity.HIGH) -> ScoredIssue:
    return ScoredIssue(
        rule_id=f"{category}.rule",
        category=category,
        severity=severity,
        confidence_score=1.0,
        affected_url_count=1,
    )


def test_score_all_categories_omits_clean_categories_without_known_categories():
    # Old (buggy) behavior, preserved when the caller doesn't pass known_categories:
    # a category with zero issues never appears at all.
    results = score_all_categories([_issue("technical_seo")])
    categories = {r.category for r in results}
    assert categories == {"technical_seo"}


def test_score_all_categories_includes_clean_categories_as_100():
    results = score_all_categories(
        [_issue("technical_seo")],
        known_categories=["technical_seo", "security", "accessibility"],
    )
    by_cat = {r.category: r for r in results}
    assert set(by_cat) == {"technical_seo", "security", "accessibility"}
    assert by_cat["security"].score == 100.0
    assert by_cat["security"].scoring_breakdown["issue_count"] == 0
    assert by_cat["accessibility"].score == 100.0
    assert by_cat["technical_seo"].score < 100.0


def test_compute_composite_scores_weights_clean_categories_in():
    # Reproduces the reported bug: overall_health should be boosted by clean
    # categories, not computed only over the dirty ones.
    dirty_only = score_all_categories([_issue("technical_seo")])
    with_clean = score_all_categories(
        [_issue("technical_seo")],
        known_categories=["technical_seo", "security", "accessibility"],
    )

    composite_dirty_only = {c.category: c.score for c in compute_composite_scores(dirty_only)}
    composite_with_clean = {c.category: c.score for c in compute_composite_scores(with_clean)}

    # Without clean categories, overall_health is computed purely from the
    # single dirty category (renormalized weight of 1.0) -> equals its raw score.
    dirty_score = dirty_only[0].score
    assert composite_dirty_only["overall_health"] == dirty_score

    # With clean categories included, overall_health must be strictly higher
    # than the dirty-only computation, since 100/100 categories are now
    # pulling the weighted average up instead of being ignored.
    assert composite_with_clean["overall_health"] > composite_dirty_only["overall_health"]


def test_compute_composite_scores_all_clean_is_100():
    results = score_all_categories([], known_categories=["security", "accessibility"])
    composites = {c.category: c.score for c in compute_composite_scores(results)}
    assert composites["security_score"] == 100.0
    assert composites["accessibility_score"] == 100.0
