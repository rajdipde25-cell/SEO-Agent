"""Prioritized action plan generation.

Ranks issues by an explainable priority score combining severity, confidence,
and breadth, then classifies effort and flags quick wins. Pure functions over
lightweight inputs so this is trivially testable and reused by exports.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.core.enums import Severity

# Impact component of priority (distinct from scoring's deduction weights: here
# we rank *what to do first*, which is severity-dominant).
SEVERITY_IMPACT: dict[Severity, float] = {
    Severity.CRITICAL: 100.0,
    Severity.HIGH: 60.0,
    Severity.MEDIUM: 30.0,
    Severity.LOW: 12.0,
    Severity.INFO: 4.0,
}

# Heuristic effort estimate per audit category. Categories not listed default
# to "medium". Reflects typical implementation cost, not importance.
CATEGORY_EFFORT: dict[str, str] = {
    "onpage_seo": "low",
    "schema_validation": "low",
    "social_preview": "low",
    "image_seo": "low",
    "search_essentials": "medium",
    "technical_seo": "medium",
    "internal_linking": "medium",
    "content_quality": "high",
    "eeat": "high",
    "geo_ai_search": "medium",
    "accessibility": "medium",
    "security": "medium",
    "core_web_vitals": "high",
    "performance": "high",
    "mobile_usability": "medium",
    "duplicate_content": "medium",
    "crawl_budget": "medium",
    "js_rendering": "high",
    "international_seo": "high",
    "local_seo": "medium",
    "competitor_benchmark": "medium",
}

_EFFORT_RANK = {"low": 0, "medium": 1, "high": 2}


@dataclass
class PlanInput:
    issue_id: str
    rule_id: str
    category: str
    severity: Severity
    confidence_score: float
    affected_url_count: int


@dataclass
class PlanItem:
    issue_id: str
    priority_rank: int
    priority_score: float
    effort: str
    quick_win: bool


def _priority_score(item: PlanInput) -> float:
    impact = SEVERITY_IMPACT.get(item.severity, 10.0)
    breadth = 1.0 + min(1.0, item.affected_url_count / 50.0)  # up to 2x for site-wide
    return round(impact * item.confidence_score * breadth, 3)


def build_action_plan(items: list[PlanInput]) -> list[PlanItem]:
    """Return ranked PlanItems (rank 1 = do first). A quick win = high priority
    achievable with low effort — the items worth doing this week."""
    scored: list[tuple[float, PlanInput]] = [(_priority_score(i), i) for i in items]
    # Sort by priority desc, then lower effort first as a tiebreak.
    scored.sort(key=lambda t: (-t[0], _EFFORT_RANK.get(CATEGORY_EFFORT.get(t[1].category, "medium"), 1)))

    plan: list[PlanItem] = []
    for rank, (score, item) in enumerate(scored, start=1):
        effort = CATEGORY_EFFORT.get(item.category, "medium")
        quick_win = effort == "low" and score >= SEVERITY_IMPACT[Severity.MEDIUM]
        plan.append(
            PlanItem(
                issue_id=item.issue_id,
                priority_rank=rank,
                priority_score=score,
                effort=effort,
                quick_win=quick_win,
            )
        )
    return plan
