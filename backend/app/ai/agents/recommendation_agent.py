"""Recommendation agent: optionally enriches an issue's remediation advice
using the configured LLM gateway. ALWAYS degrades gracefully — if no provider
is configured (execute_chat returns None) or anything fails, it returns the
deterministic guidance unchanged. AI never adds facts, only phrasing/clarity.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from app.ai.context.builder import issue_to_context
from app.ai.providers.base import ChatMessage
from app.ai.providers.gateway import execute_chat
from app.core.enums import AITaskType

logger = logging.getLogger(__name__)

_SYSTEM = (
    "You are an SEO/web-engineering assistant. You will be given a single, "
    "already-verified issue with evidence-based fields. Rewrite the remediation "
    "guidance to be clearer and more actionable for a developer. STRICT RULES: "
    "do not invent new facts, metrics, URLs, or claims; do not contradict the "
    "provided fields; keep it concise. Output only the improved guidance text."
)


async def enrich_guidance(db, organization_id: uuid.UUID, issue: Any) -> str:
    """Return improved guidance, or the original if AI is unavailable."""
    original = getattr(issue, "implementation_guidance", "") or ""
    ctx = issue_to_context(issue)
    user = (
        f"Issue: {ctx['title']}\n"
        f"Category: {ctx['category']} | Severity: {ctx['severity']} | "
        f"Confidence: {ctx['confidence_score']}\n"
        f"Problem: {ctx['description']}\n"
        f"Current guidance: {original}\n\n"
        f"Rewrite the guidance (only the guidance)."
    )
    try:
        result = await execute_chat(
            db,
            organization_id,
            AITaskType.RECOMMENDATION,
            [ChatMessage(role="system", content=_SYSTEM), ChatMessage(role="user", content=user)],
            max_tokens=500,
        )
    except Exception as exc:
        logger.warning("Recommendation enrichment failed, using deterministic guidance: %s", exc)
        return original
    if result is None or not result.text.strip():
        return original
    return result.text.strip()
