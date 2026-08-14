"""GEO Strategy agent: synthesizes a Generative-Engine-Optimization strategy
from the scan's GEO/AI-search findings. Degrades to a deterministic,
template-built strategy when no LLM provider is configured.

Honesty constraint baked into the system prompt: GEO readiness is heuristic
(no AI engine publishes a compliance API), so the output must be framed as
best-practice guidance, never as certified compliance.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from app.ai.providers.base import ChatMessage
from app.ai.providers.gateway import execute_chat
from app.core.enums import AITaskType

logger = logging.getLogger(__name__)

_SYSTEM = (
    "You are a Generative Engine Optimization (GEO) strategist. Using ONLY the "
    "provided heuristic findings, write a prioritized strategy to improve the "
    "site's readiness to be cited by AI answer engines (ChatGPT, Google AI "
    "Overviews, Perplexity, Claude). Be explicit that these are best-practice "
    "heuristics, not certified compliance with any AI product. Do not invent "
    "metrics or capabilities. Output clear markdown."
)


def _deterministic_strategy(geo_issues: list[Any]) -> str:
    if not geo_issues:
        return (
            "# GEO Strategy\n\n"
            "No GEO/AI-search issues were detected in this scan. Maintain answer-first "
            "content structure, keep FAQ/HowTo/Article schema current, ensure content is "
            "server-rendered, and consider publishing an llms.txt. These are best-practice "
            "heuristics for AI answer engines, not certified compliance measures."
        )
    lines = [
        "# GEO Strategy (heuristic best practices — not certified compliance)\n",
        "Prioritized actions to improve readiness for AI answer engines:\n",
    ]
    for idx, issue in enumerate(sorted(geo_issues, key=lambda i: getattr(i, "confidence_score", 0), reverse=True), 1):
        title = getattr(issue, "title", "")
        guidance = getattr(issue, "implementation_guidance", "")
        lines.append(f"{idx}. **{title}** — {guidance}")
    return "\n".join(lines)


async def generate_strategy(db, organization_id: uuid.UUID, geo_issues: list[Any]) -> str:
    """Return a GEO strategy doc. AI-enhanced when available, else deterministic."""
    fallback = _deterministic_strategy(geo_issues)
    if not geo_issues:
        return fallback

    findings = "\n".join(
        f"- {getattr(i, 'title', '')} (confidence {getattr(i, 'confidence_score', '?')}): "
        f"{getattr(i, 'implementation_guidance', '')}"
        for i in geo_issues
    )
    try:
        result = await execute_chat(
            db,
            organization_id,
            AITaskType.GEO_ANALYSIS,
            [ChatMessage(role="system", content=_SYSTEM), ChatMessage(role="user", content=f"Findings:\n{findings}")],
            max_tokens=1200,
        )
    except Exception as exc:
        logger.warning("GEO strategy generation failed, using deterministic version: %s", exc)
        return fallback
    if result is None or not result.text.strip():
        return fallback
    return result.text.strip()
