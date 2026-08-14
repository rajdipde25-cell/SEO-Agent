"""AI layer public API.

The ONE module the rest of the app imports for AI features. Every function
degrades gracefully to a deterministic result when no LLM provider is
configured, so the platform is fully functional without any AI. AI enriches;
it never produces the underlying audit facts.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from app.ai.agents import geo_strategy_agent, patch_agent, recommendation_agent
from app.ai.prompts import library
from app.core.enums import PromptTool, TechStack

logger = logging.getLogger(__name__)


def _coerce_stack(tech_stack: str | TechStack | None) -> TechStack:
    if isinstance(tech_stack, TechStack):
        return tech_stack
    try:
        return TechStack(str(tech_stack))
    except ValueError:
        return TechStack.UNKNOWN


# --- Deterministic (no AI, no DB) --------------------------------------------
def build_ai_prompt(issue: Any, tech_stack: str | TechStack | None) -> str:
    """Default per-issue coding prompt stored on Issue.ai_prompt."""
    return library.default_ai_prompt(issue, _coerce_stack(tech_stack))


def build_prompt_pack(issue: Any, tech_stack: str | TechStack | None) -> list[dict]:
    """All-tools prompt pack for the Auto-Fix 'AI Prompt Pack' export."""
    stack = _coerce_stack(tech_stack)
    return [
        {"tool": p.tool.value, "tech_stack": p.tech_stack, "version": p.version, "text": p.text}
        for p in library.render_all_tools(issue, stack)
    ]


def render_prompt_for_tool(issue: Any, tool: PromptTool, tech_stack: str | TechStack | None) -> str:
    return library.render_prompt(issue, tool, _coerce_stack(tech_stack)).text


# --- AI-enhanced (optional; safe fallbacks) ----------------------------------
async def enrich_issue_guidance(db, organization_id: uuid.UUID, issue: Any) -> str:
    return await recommendation_agent.enrich_guidance(db, organization_id, issue)


async def generate_geo_strategy(db, organization_id: uuid.UUID, geo_issues: list[Any]) -> str:
    return await geo_strategy_agent.generate_strategy(db, organization_id, geo_issues)


async def generate_ai_patch(
    db,
    organization_id: uuid.UUID,
    issue: Any,
    *,
    file_path: str | None = None,
    file_content: str | None = None,
    tech_stack: str | TechStack | None = None,
) -> str | None:
    return await patch_agent.generate_patch_diff(
        db, organization_id, issue,
        file_path=file_path, file_content=file_content,
        tech_stack=_coerce_stack(tech_stack).value,
    )
