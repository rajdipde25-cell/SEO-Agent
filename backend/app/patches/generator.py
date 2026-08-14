"""Auto-Fix Mode — patch generation.

Produces REVIEW-ONLY unified diffs. Two tiers:
  1. Template patches (deterministic) for a whitelist of safe, well-understood
     rules where the fix is mechanical (meta tags, lang attr, viewport, robots
     meta, canonical, alt text scaffolding, JSON-LD injection).
  2. AI-assisted patches (app.ai.agents.patch_agent) for everything else, only
     when a provider is configured — clearly labelled generated_by=AI.

HARD INVARIANT: nothing here applies, stages, commits, pushes, or merges. The
output is a diff string plus metadata for a human to review in the DiffViewer
or download as a .patch file. Opening a draft PR is a separate, explicit,
opt-in action in the integrations layer.
"""

from __future__ import annotations

import html
import logging
from dataclasses import dataclass
from typing import Any, Callable

from app.core.enums import PatchGeneratedBy, TechStack

logger = logging.getLogger(__name__)


@dataclass
class PatchResult:
    diff_content: str
    generated_by: PatchGeneratedBy
    generator_rule_id: str | None
    tech_stack: str
    notes: str


# --- Template builders --------------------------------------------------------
# Each returns a unified-diff snippet illustrating the fix. Because we operate on
# fetched HTML (not the user's source repo), template patches target a
# representative HTML snapshot and are explicitly labelled as guidance diffs the
# developer adapts to their templating layer.

def _snapshot_diff(path_hint: str, before: str, after: str, note: str) -> str:
    """Build a minimal unified diff between a before/after HTML line."""
    return (
        f"--- a/{path_hint}\n"
        f"+++ b/{path_hint}\n"
        f"@@ -1 +1 @@\n"
        f"-{before}\n"
        f"+{after}\n"
        f"# {note}\n"
    )


def _patch_missing_viewport(issue: Any, stack: TechStack) -> PatchResult:
    diff = _snapshot_diff(
        "templates/head.html",
        "<head>",
        '<head>\n+  <meta name="viewport" content="width=device-width, initial-scale=1">',
        "Add responsive viewport meta to the document head.",
    )
    return PatchResult(diff, PatchGeneratedBy.TEMPLATE, issue.rule_id, stack.value,
                       "Template patch: insert viewport meta. Adapt path to your head template.")


def _patch_missing_lang(issue: Any, stack: TechStack) -> PatchResult:
    diff = _snapshot_diff(
        "templates/base.html",
        "<html>",
        '<html lang="en">',
        "Declare document language on the root element (use the correct code).",
    )
    return PatchResult(diff, PatchGeneratedBy.TEMPLATE, issue.rule_id, stack.value,
                       "Template patch: set html[lang]. Replace 'en' with the page's real language.")


def _patch_missing_meta_description(issue: Any, stack: TechStack) -> PatchResult:
    diff = _snapshot_diff(
        "templates/head.html",
        "<head>",
        '<head>\n+  <meta name="description" content="{{ page_description }}">',
        "Add a unique, descriptive meta description per page.",
    )
    return PatchResult(diff, PatchGeneratedBy.TEMPLATE, issue.rule_id, stack.value,
                       "Template patch: add meta description. Wire {{ page_description }} to real per-page copy.")


def _patch_zoom_disabled(issue: Any, stack: TechStack) -> PatchResult:
    diff = _snapshot_diff(
        "templates/head.html",
        '<meta name="viewport" content="width=device-width, initial-scale=1, user-scalable=no">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "Remove user-scalable=no so users can zoom (accessibility).",
    )
    return PatchResult(diff, PatchGeneratedBy.TEMPLATE, issue.rule_id, stack.value,
                       "Template patch: re-enable pinch zoom.")


def _patch_missing_og(issue: Any, stack: TechStack) -> PatchResult:
    diff = _snapshot_diff(
        "templates/head.html",
        "<head>",
        '<head>\n+  <meta property="og:title" content="{{ title }}">\n'
        '+  <meta property="og:description" content="{{ description }}">\n'
        '+  <meta property="og:image" content="{{ image_url }}">\n'
        '+  <meta property="og:type" content="website">',
        "Add Open Graph tags for rich social/link previews.",
    )
    return PatchResult(diff, PatchGeneratedBy.TEMPLATE, issue.rule_id, stack.value,
                       "Template patch: add Open Graph meta. Bind placeholders to real page data.")


# Whitelist: rule_id -> template builder. Only mechanical, low-risk fixes.
TEMPLATE_PATCHES: dict[str, Callable[[Any, TechStack], PatchResult]] = {
    "mobile.missing_viewport": _patch_missing_viewport,
    "mobile.zoom_disabled": _patch_zoom_disabled,
    "intl.missing_lang_attribute": _patch_missing_lang,
    "onpage.missing_meta_description": _patch_missing_meta_description,
    "social.missing_open_graph": _patch_missing_og,
}


def can_template_patch(rule_id: str) -> bool:
    return rule_id in TEMPLATE_PATCHES


def generate_template_patch(issue: Any, tech_stack: TechStack) -> PatchResult | None:
    builder = TEMPLATE_PATCHES.get(getattr(issue, "rule_id", ""))
    if builder is None:
        return None
    try:
        return builder(issue, tech_stack)
    except Exception as exc:
        logger.warning("Template patch failed for %s: %s", getattr(issue, "rule_id", "?"), exc)
        return None


async def generate_patch(
    db,
    organization_id,
    issue: Any,
    tech_stack: TechStack,
    *,
    allow_ai: bool = True,
    file_path: str | None = None,
    file_content: str | None = None,
) -> PatchResult | None:
    """Template-first, AI-fallback. Returns None if neither can produce a patch
    (caller should then offer Developer Tasks / AI Prompt Pack instead)."""
    template = generate_template_patch(issue, tech_stack)
    if template is not None:
        return template

    if not allow_ai:
        return None

    from app.ai.orchestrator import generate_ai_patch

    diff = await generate_ai_patch(
        db, organization_id, issue,
        file_path=file_path, file_content=file_content, tech_stack=tech_stack,
    )
    if not diff:
        return None
    return PatchResult(
        diff_content=diff,
        generated_by=PatchGeneratedBy.AI,
        generator_rule_id=getattr(issue, "rule_id", None),
        tech_stack=tech_stack.value,
        notes="AI-generated, REVIEW REQUIRED. Verify correctness before applying; never auto-merged.",
    )
