"""Prompt Library — reusable, versioned templates that turn an Issue into a
ready-to-use instruction for a specific AI coding assistant (or a human dev).

100% DETERMINISTIC: this module needs no LLM and no API key. It renders prompts
purely from the issue's own evidence-based fields, so the "AI Prompt Pack"
export and the per-issue `ai_prompt` field work even with zero providers
configured. The optional LLM layer (app.ai.agents) only *rephrases/enriches*
what this produces — it never invents facts.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.core.enums import PromptTool, TechStack


class IssueLike(Protocol):
    rule_id: str
    category: str
    title: str
    description: str
    affected_urls: list[str]
    implementation_guidance: str
    tech_stack_guidance: dict


PROMPT_LIBRARY_VERSION = "1.0.0"


@dataclass
class RenderedPrompt:
    tool: PromptTool
    tech_stack: str
    text: str
    version: str = PROMPT_LIBRARY_VERSION


def _stack_guidance(issue: IssueLike, tech_stack: TechStack) -> str:
    guidance = issue.tech_stack_guidance or {}
    return guidance.get(tech_stack.value) or guidance.get("manual") or issue.implementation_guidance


def _url_block(issue: IssueLike, limit: int = 15) -> str:
    urls = issue.affected_urls[:limit]
    extra = len(issue.affected_urls) - len(urls)
    lines = "\n".join(f"  - {u}" for u in urls) if urls else "  - (site-wide / see report)"
    if extra > 0:
        lines += f"\n  - ...and {extra} more (see full report)"
    return lines


# --- Per-tool templates. Each returns a complete, self-contained prompt. ------
def _claude_code(issue: IssueLike, tech_stack: TechStack) -> str:
    return (
        f"You are fixing a specific, evidence-backed SEO/quality issue in a "
        f"{tech_stack.value} codebase.\n\n"
        f"## Issue: {issue.title}\n"
        f"Rule: {issue.rule_id} (category: {issue.category})\n\n"
        f"## What's wrong\n{issue.description}\n\n"
        f"## Affected URLs\n{_url_block(issue)}\n\n"
        f"## Required fix (for {tech_stack.value})\n{_stack_guidance(issue, tech_stack)}\n\n"
        f"## Instructions\n"
        f"1. Locate the template/component/config responsible for the affected URLs.\n"
        f"2. Apply the fix above. Do not change unrelated behavior.\n"
        f"3. Show the diff and briefly explain what you changed and why.\n"
        f"4. If the fix can't be verified from code alone, say what to check in the browser.\n"
    )


def _cursor(issue: IssueLike, tech_stack: TechStack) -> str:
    return (
        f"Fix this {tech_stack.value} SEO issue.\n\n"
        f"Problem: {issue.title}\n{issue.description}\n\n"
        f"Fix: {_stack_guidance(issue, tech_stack)}\n\n"
        f"Affected URLs:\n{_url_block(issue)}\n\n"
        f"Find the relevant file(s), apply the change, and keep edits minimal and scoped."
    )


def _copilot(issue: IssueLike, tech_stack: TechStack) -> str:
    return (
        f"// TASK: {issue.title} ({issue.rule_id})\n"
        f"// Stack: {tech_stack.value}\n"
        f"// Problem: {issue.description.splitlines()[0] if issue.description else ''}\n"
        f"// Fix: {_stack_guidance(issue, tech_stack)}\n"
        f"// Apply the fix in the file responsible for the affected routes/templates."
    )


def _gemini_cli(issue: IssueLike, tech_stack: TechStack) -> str:
    return (
        f"Task: resolve the SEO issue '{issue.title}' in this {tech_stack.value} project.\n\n"
        f"Details: {issue.description}\n\n"
        f"How to fix: {_stack_guidance(issue, tech_stack)}\n\n"
        f"Affected URLs:\n{_url_block(issue)}\n\n"
        f"Edit the appropriate files, then summarize the changes."
    )


def _manual(issue: IssueLike, tech_stack: TechStack) -> str:
    return (
        f"Implementation task: {issue.title}\n\n"
        f"Why it matters: {issue.description}\n\n"
        f"Steps ({tech_stack.value}):\n{_stack_guidance(issue, tech_stack)}\n\n"
        f"Apply to these URLs / templates:\n{_url_block(issue)}"
    )


_RENDERERS = {
    PromptTool.CLAUDE_CODE: _claude_code,
    PromptTool.CURSOR: _cursor,
    PromptTool.COPILOT: _copilot,
    PromptTool.GEMINI_CLI: _gemini_cli,
    PromptTool.MANUAL: _manual,
}


def render_prompt(issue: IssueLike, tool: PromptTool, tech_stack: TechStack) -> RenderedPrompt:
    renderer = _RENDERERS.get(tool, _manual)
    return RenderedPrompt(tool=tool, tech_stack=tech_stack.value, text=renderer(issue, tech_stack))


def render_all_tools(issue: IssueLike, tech_stack: TechStack) -> list[RenderedPrompt]:
    return [render_prompt(issue, tool, tech_stack) for tool in PromptTool]


def default_ai_prompt(issue: IssueLike, tech_stack: TechStack) -> str:
    """The single prompt stored on Issue.ai_prompt — Claude Code flavor by default."""
    return render_prompt(issue, PromptTool.CLAUDE_CODE, tech_stack).text
