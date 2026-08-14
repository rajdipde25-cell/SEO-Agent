"""Builds compact, safe LLM context from audit data.

Two rules enforced here:
  1. AI ENRICHES, NEVER INVENTS: the context is the issue's own evidence-based
     fields. Agents are instructed to rewrite/prioritize, not to add new facts.
  2. NO SECRET LEAKAGE: any obvious secret-looking token is redacted before it
     is placed into a prompt.
"""

from __future__ import annotations

import re
from typing import Any

_SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9]{16,}|AIza[A-Za-z0-9_\-]{20,}|ghp_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|Bearer\s+[A-Za-z0-9._\-]{16,})"
)


def redact(text: str) -> str:
    if not text:
        return text
    return _SECRET_RE.sub("[REDACTED]", text)


def issue_to_context(issue: Any) -> dict:
    """Serialize an Issue (dataclass or ORM row) into a minimal dict for prompts."""
    def g(name: str, default=None):
        return getattr(issue, name, default)

    return {
        "rule_id": g("rule_id"),
        "category": g("category"),
        "title": redact(g("title", "") or ""),
        "description": redact(g("description", "") or ""),
        "severity": getattr(g("severity"), "value", g("severity")),
        "confidence_score": g("confidence_score"),
        "business_impact": redact(g("business_impact", "") or ""),
        "seo_impact": redact(g("seo_impact", "") or ""),
        "affected_url_count": len(g("affected_urls", []) or []),
        "implementation_guidance": redact(g("implementation_guidance", "") or ""),
    }


def issues_summary_context(issues: list[Any], limit: int = 40) -> dict:
    """A scan-level summary for report/GEO/executive generation."""
    by_cat: dict[str, int] = {}
    by_sev: dict[str, int] = {}
    top: list[dict] = []
    for i in issues:
        cat = getattr(i, "category", "unknown")
        sev = getattr(getattr(i, "severity", None), "value", "unknown")
        by_cat[cat] = by_cat.get(cat, 0) + 1
        by_sev[sev] = by_sev.get(sev, 0) + 1
    for i in issues[:limit]:
        top.append(issue_to_context(i))
    return {
        "total_issues": len(issues),
        "by_category": by_cat,
        "by_severity": by_sev,
        "top_issues": top,
    }
