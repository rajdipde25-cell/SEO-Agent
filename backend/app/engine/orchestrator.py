"""Scan orchestrator: the single entry point that turns a website URL into a
complete, evidence-backed audit result.

Pipeline:
    crawl -> detect tech stack -> capture evidence -> run all audit plugins
    -> build link graph -> score -> prioritize -> derive owned POEM entries

Deliberately DB-agnostic: returns an in-memory `ScanResult`. Persistence is
done by app.workers.tasks so this module stays unit-testable without a
database and without Celery. Plugin failures and per-page crawl failures are
isolated — one broken plugin never aborts the whole scan.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

from app.audits.base import AuditPlugin, Issue, PluginRegistry, ScanContext
from app.core.enums import ArtifactType, Severity, TechStack
from app.crawler.types import PageRecord
from app.detectors.tech_stack import detect_tech_stack
from app.engine import action_plan as ap
from app.engine import scoring
from app.engine.graph_builder import GraphSummary, build_graph
from app.engine.poem_builder import POEMEntryDraft, build_owned_entries
from app.evidence_store.store import EvidenceStore, StoredArtifact

logger = logging.getLogger(__name__)


@dataclass
class ScanResult:
    pages: list[PageRecord]
    tech_stack: dict[str, Any]
    issues: list[Issue]
    category_scores: list[scoring.CategoryScoreResult]
    composite_scores: list[scoring.CategoryScoreResult]
    action_plan: list[ap.PlanItem]
    graph_per_page: dict[str, dict]
    graph_summary: GraphSummary
    poem_owned: list[POEMEntryDraft]
    evidence_artifacts: list[StoredArtifact]
    pages_crawled: int
    poem_paid_earned: list[POEMEntryDraft] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


async def _run_crawl(
    root_url: str,
    config: dict[str, Any],
    on_page_crawled: Callable[[int], Awaitable[None]] | None = None,
):
    """Import lazily so unit tests can monkeypatch or skip Playwright."""
    from app.crawler.discovery import CrawlConfig, run_crawl

    crawl_config = CrawlConfig(
        root_url=root_url,
        max_pages=config.get("max_pages", 500),
        max_depth=config.get("max_depth", 8),
        render_sample_rate=config.get("render_sample_rate", 1.0),
        per_page_timeout_s=config.get("per_page_timeout_s", 45.0),
        overall_timeout_s=config.get("overall_timeout_s", 900.0),
        on_page_crawled=on_page_crawled,
    )
    return await run_crawl(crawl_config)


def _capture_evidence(
    store: EvidenceStore, scan_id: str, pages: list[PageRecord], screenshots: dict
) -> list[StoredArtifact]:
    """Persist per-page raw artifacts so every finding is independently auditable."""
    artifacts: list[StoredArtifact] = []
    for page in pages:
        url = page.get("final_url") or page.get("url", "")
        try:
            if page.get("html_raw"):
                artifacts.append(
                    store.save_text(scan_id, ArtifactType.HTML_SNAPSHOT, page["html_raw"], page_url=url)
                )
            if page.get("headers"):
                artifacts.append(
                    store.save_json(scan_id, ArtifactType.HTTP_HEADERS, page["headers"], page_url=url)
                )
            if page.get("lighthouse"):
                artifacts.append(
                    store.save_json(scan_id, ArtifactType.LIGHTHOUSE_JSON, page["lighthouse"], page_url=url)
                )
            if page.get("network_requests"):
                artifacts.append(
                    store.save_json(
                        scan_id, ArtifactType.NETWORK_WATERFALL, page["network_requests"], page_url=url
                    )
                )
            if page.get("structured_data"):
                artifacts.append(
                    store.save_json(scan_id, ArtifactType.SCHEMA_JSON, page["structured_data"], page_url=url)
                )
            if page.get("axe_results"):
                artifacts.append(
                    store.save_json(scan_id, ArtifactType.AXE_RESULTS, page["axe_results"], page_url=url)
                )
            shots = screenshots.get(url) if screenshots else None
            if shots is not None:
                desktop = getattr(shots, "desktop_bytes", None) or (
                    shots.get("desktop_bytes") if isinstance(shots, dict) else None
                )
                if desktop:
                    artifacts.append(
                        store.save_bytes(
                            scan_id, ArtifactType.SCREENSHOT, desktop,
                            page_url=url, discriminator=f"{url}#desktop",
                        )
                    )
        except Exception as exc:  # never let evidence capture abort a scan
            logger.warning("Evidence capture failed for %s: %s", url, exc)
    return artifacts


def _run_plugins(context: ScanContext) -> tuple[list[Issue], list[str], list[str]]:
    PluginRegistry.discover()
    issues: list[Issue] = []
    warnings: list[str] = []
    ran_categories: list[str] = []
    for plugin_cls in PluginRegistry.all():
        try:
            plugin: AuditPlugin = plugin_cls()
            found = plugin.run(context) or []
            issues.extend(found)
            ran_categories.append(plugin_cls.plugin_id)
            logger.info("Plugin %s produced %d issues", plugin_cls.plugin_id, len(found))
        except Exception as exc:  # isolate plugin failures
            msg = f"Plugin {getattr(plugin_cls, 'plugin_id', plugin_cls.__name__)} failed: {exc}"
            logger.exception(msg)
            warnings.append(msg)
    return issues, warnings, ran_categories


def _to_scored(issues: list[Issue]) -> list[scoring.ScoredIssue]:
    return [
        scoring.ScoredIssue(
            rule_id=i.rule_id,
            category=i.category,
            severity=i.severity,
            confidence_score=i.confidence_score,
            affected_url_count=len(i.affected_urls),
        )
        for i in issues
    ]


async def _build_earned_entries_safe(root_url: str, organization_id: str) -> list[POEMEntryDraft]:
    try:
        from app.integrations.poem_researcher import build_earned_entries
        return await build_earned_entries(root_url=root_url, organization_id=organization_id)
    except Exception:
        logger.warning("Earned POEM researcher raised unexpectedly for %s", root_url)
        return []


async def run_scan(
    scan_id: str,
    root_url: str,
    config: dict[str, Any] | None = None,
    on_page_crawled: Callable[[int], Awaitable[None]] | None = None,
) -> ScanResult:
    config = config or {}
    warnings: list[str] = []

    # 1) Crawl
    try:
        crawl = await _run_crawl(root_url, config, on_page_crawled)
        pages: list[PageRecord] = list(getattr(crawl, "pages", []) or [])
        screenshots = getattr(crawl, "screenshots", {}) or {}
    except Exception as exc:
        logger.exception("Crawl failed for %s", root_url)
        raise RuntimeError(f"Crawl failed: {exc}") from exc

    # 2) Tech stack
    try:
        tech = detect_tech_stack(pages) if pages else {"primary": TechStack.UNKNOWN, "signals": [], "confidence": 0.0}
    except Exception as exc:
        logger.warning("Tech detection failed: %s", exc)
        tech = {"primary": TechStack.UNKNOWN, "signals": [], "confidence": 0.0}
    primary = tech.get("primary", TechStack.UNKNOWN)
    tech_stack_enum = primary if isinstance(primary, TechStack) else TechStack(str(primary))

    # 3) Evidence capture (best-effort). _capture_evidence does synchronous
    # disk/S3 I/O per page; offload to a thread so it doesn't block the loop.
    store = EvidenceStore()
    evidence_artifacts = await asyncio.to_thread(_capture_evidence, store, scan_id, pages, screenshots)

    # 4) Audit plugins
    context = ScanContext(
        website_id=config.get("website_id", ""),
        root_url=root_url,
        tech_stack=tech_stack_enum,
        tech_stack_signals=tech.get("signals", []),
        pages=pages,
        competitor_urls=config.get("competitor_urls", []),
        config=config,
    )
    issues, plugin_warnings, ran_categories = await asyncio.to_thread(_run_plugins, context)
    warnings.extend(plugin_warnings)

    # Populate each issue's deterministic coding prompt (tailored to detected
    # stack). This needs no AI provider — the AI layer only enriches later.
    try:
        from app.ai.orchestrator import build_ai_prompt

        for issue in issues:
            if not issue.ai_prompt:
                issue.ai_prompt = build_ai_prompt(issue, tech_stack_enum)
    except Exception as exc:  # never let prompt rendering break a scan
        logger.warning("AI prompt rendering skipped: %s", exc)

    # 5) Link graph
    graph_per_page, graph_summary = build_graph(pages)

    # 6) Scoring
    scored = _to_scored(issues)
    category_scores = scoring.score_all_categories(scored, known_categories=ran_categories)
    composite_scores = scoring.compute_composite_scores(category_scores)

    # 7) Action plan (needs stable issue ids; orchestrator uses rule_id+index as
    #    a placeholder id — tasks.py rewrites these to real DB ids after insert.)
    plan_inputs = [
        ap.PlanInput(
            issue_id=f"{i.rule_id}#{idx}",
            rule_id=i.rule_id,
            category=i.category,
            severity=i.severity,
            confidence_score=i.confidence_score,
            affected_url_count=len(i.affected_urls),
        )
        for idx, i in enumerate(issues)
    ]
    plan = ap.build_action_plan(plan_inputs)

    # 8) Owned POEM entries
    composite_map = {c.category: c.score for c in composite_scores}
    counts_by_cat: dict[str, int] = {}
    for i in issues:
        counts_by_cat[i.category] = counts_by_cat.get(i.category, 0) + 1
    poem_owned = build_owned_entries(
        scan_id=scan_id,
        composite_scores=composite_map,
        issue_counts_by_category=counts_by_cat,
        pages_crawled=len(pages),
    )

    # 9) Earned POEM entries — run in parallel with the return path; never blocks
    organization_id = config.get("organization_id", "")
    earned_task = (
        asyncio.create_task(_build_earned_entries_safe(root_url, organization_id))
        if organization_id
        else None
    )

    poem_earned = await earned_task if earned_task is not None else []

    return ScanResult(
        pages=pages,
        tech_stack={
            "primary": tech_stack_enum.value,
            "signals": tech.get("signals", []),
            "confidence": tech.get("confidence", 0.0),
        },
        issues=issues,
        category_scores=category_scores,
        composite_scores=composite_scores,
        action_plan=plan,
        graph_per_page=graph_per_page,
        graph_summary=graph_summary,
        poem_owned=poem_owned,
        poem_paid_earned=poem_earned,
        evidence_artifacts=evidence_artifacts,
        pages_crawled=len(pages),
        warnings=warnings,
    )
