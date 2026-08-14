"""Patch agent: AI-assisted generation of a *review-only* unified diff for
issues that can't be fixed by a deterministic template.

Returns None when no provider is configured or generation fails — the caller
(app.patches) then falls back to emitting developer tasks / prompts instead.
NOTHING here applies, commits, or pushes anything: the output is a diff string
for human review.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from app.ai.context.builder import issue_to_context, redact
from app.ai.providers.base import ChatMessage
from app.ai.providers.gateway import execute_chat
from app.core.enums import AITaskType

logger = logging.getLogger(__name__)

_SYSTEM = (
    "You generate MINIMAL, review-only unified diffs to fix a specific, verified "
    "web/SEO issue. Rules: output ONLY a valid unified diff (--- / +++ / @@ "
    "hunks), no prose. Change as little as possible. If you cannot produce a "
    "safe, correct diff from the provided context, output exactly NO_PATCH. "
    "Never fabricate file contents you weren't given."
)


async def generate_patch_diff(
    db,
    organization_id: uuid.UUID,
    issue: Any,
    *,
    file_path: str | None = None,
    file_content: str | None = None,
    tech_stack: str = "manual",
) -> str | None:
    """Return a unified diff string, or None if unavailable/declined."""
    ctx = issue_to_context(issue)
    context_block = f"Tech stack: {tech_stack}\nIssue: {ctx['title']}\nFix needed: {ctx['implementation_guidance']}\n"
    if file_path and file_content is not None:
        context_block += (
            f"\nFile: {file_path}\n"
            f"Current content:\n```\n{redact(file_content)[:6000]}\n```\n"
            f"Produce a unified diff against this exact file."
        )
    else:
        context_block += (
            "\nNo source file was provided. If you cannot produce a correct diff "
            "without the file, output NO_PATCH."
        )

    try:
        result = await execute_chat(
            db,
            organization_id,
            AITaskType.PATCH_GENERATION,
            [ChatMessage(role="system", content=_SYSTEM), ChatMessage(role="user", content=context_block)],
            temperature=0.0,
            max_tokens=1500,
        )
    except Exception as exc:
        logger.warning("AI patch generation failed for %s: %s", ctx.get("rule_id"), exc)
        return None

    if result is None:
        return None
    text = result.text.strip()
    if not text or "NO_PATCH" in text or ("---" not in text and "@@" not in text):
        return None
    return text
