"""Celery task that runs a scan end-to-end and persists it.

Contract (frozen, called by app.api.scans):
    run_scan_job.delay(website_id: str, scan_id: str)

Runs the async engine.orchestrator inside the sync Celery worker via
asyncio.run, then writes Pages, Issues, EvidenceArtifacts, CategoryScores,
ActionPlanItems, owned POEMEntries, and the detected tech stack. Any failure
marks the scan FAILED with an error message rather than leaving it stuck.
"""

from __future__ import annotations

import asyncio
import dataclasses
import logging
import time
from datetime import datetime, timezone

from sqlalchemy import delete, select, update

from app.core.db import AsyncSessionLocal
from app.core.enums import ScanStatus
from app.engine.graph_builder import _norm
from app.engine.orchestrator import ScanResult, run_scan
from app.models.hierarchy import Website
from app.models.issue import ActionPlanItem, CategoryScore, EvidenceArtifact, Issue
from app.models.poem import POEMEntry
from app.models.scan import Page, Scan
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


def _evidence_to_dicts(evidence_list) -> list[dict]:
    out = []
    for ev in evidence_list:
        out.append(dataclasses.asdict(ev) if dataclasses.is_dataclass(ev) else dict(ev))
    return out


async def _persist(session, scan: Scan, website: Website, result: ScanResult) -> None:
    import uuid
    s_id = scan.id if isinstance(scan.id, uuid.UUID) else uuid.UUID(scan.id)
    w_id = website.id if isinstance(website.id, uuid.UUID) else uuid.UUID(website.id)

    # Tech stack on the website
    website.detected_tech_stack = result.tech_stack

    # Pages (+ link graph data)
    for page in result.pages:
        final = page.get("final_url") or page.get("url", "")
        def _norm(u):
            return u.rstrip("/")
        gp = result.graph_per_page.get(_norm(final)) if hasattr(result, "graph_per_page") and result.graph_per_page else None
        session.add(
            Page(
                scan_id=s_id,
                url=final,
                status_code=page.get("status_code"),
                depth=int(page.get("depth", 0) or 0),
                discovered_via=page.get("discovered_via"),
                is_orphan=bool(page.get("is_orphan")),
                rendered=bool(page.get("rendered")),
                link_graph_data=gp,
            )
        )

    # Issues (kept in orchestrator order so action-plan index mapping is valid)
    issue_rows: list[Issue] = []
    for issue in result.issues:
        row = Issue(
            scan_id=s_id,
            rule_id=issue.rule_id,
            category=issue.category,
            plugin_id=issue.category,
            title=issue.title,
            description=issue.description,
            evidence=_evidence_to_dicts(issue.evidence),
            affected_urls=list(issue.affected_urls)[:500],
            severity=issue.severity,
            business_impact=issue.business_impact,
            seo_impact=issue.seo_impact,
            confidence_score=issue.confidence_score,
            google_doc_url=issue.google_doc_url,
            implementation_guidance=issue.implementation_guidance,
            tech_stack_guidance=issue.tech_stack_guidance,
            ai_prompt=issue.ai_prompt,
        )
        issue_rows.append(row)
    session.add_all(issue_rows)
    await session.flush()  # assign issue ids

    # Evidence artifacts (page-level; issue linkage left null for v1)
    for art in result.evidence_artifacts:
        session.add(
            EvidenceArtifact(
                scan_id=s_id,
                issue_id=None,
                page_url=art.page_url,
                artifact_type=art.artifact_type,
                storage_path=art.storage_path,
                content_type=art.content_type,
                size_bytes=art.size_bytes,
            )
        )

    # Category + composite scores
    for cs in [*result.category_scores, *result.composite_scores]:
        session.add(
            CategoryScore(
                scan_id=s_id,
                category=cs.category,
                score=cs.score,
                max_score=cs.max_score,
                scoring_breakdown=cs.scoring_breakdown,
            )
        )

    # Action plan (map placeholder "rule_id#idx" -> real issue id)
    for item in result.action_plan:
        try:
            idx = int(str(item.issue_id).rsplit("#", 1)[-1])
            real_id = issue_rows[idx].id
        except (ValueError, IndexError):
            continue
        session.add(
            ActionPlanItem(
                scan_id=s_id,
                issue_id=real_id,
                priority_rank=item.priority_rank,
                priority_score=item.priority_score,
                effort=item.effort,
                quick_win=item.quick_win,
            )
        )

    # Owned POEM entries — delete stale AUTO entries first, then insert fresh ones
    # so each scan produces exactly one clean set instead of accumulating rows.
    from app.core.enums import POEMSource
    await session.execute(
        delete(POEMEntry).where(
            POEMEntry.website_id == w_id,
            POEMEntry.source == POEMSource.AUTO,
        )
    )
    for draft in result.poem_owned:
        session.add(
            POEMEntry(
                website_id=w_id,
                channel=draft.channel,
                source=draft.source,
                title=draft.title,
                description=draft.description,
                metrics=draft.metrics,
            )
        )

    for draft in result.poem_paid_earned:
        session.add(
            POEMEntry(
                website_id=w_id,
                channel=draft.channel,
                source=draft.source,
                title=draft.title,
                description=draft.description,
                metrics=draft.metrics,
            )
        )

    scan.pages_crawled = result.pages_crawled
    if result.warnings:
        scan.error_message = "; ".join(result.warnings)[:2000]


async def _execute_scan(website_id: str, scan_id: str) -> None:
    import uuid
    uid_scan = uuid.UUID(scan_id) if isinstance(scan_id, str) else scan_id
    uid_website = uuid.UUID(website_id) if isinstance(website_id, str) else website_id

    async with AsyncSessionLocal() as session:
        scan = (await session.execute(select(Scan).where(Scan.id == uid_scan))).scalar_one_or_none()
        if scan is None:
            logger.error("Scan %s not found; aborting job", scan_id)
            return
        website = (
            await session.execute(select(Website).where(Website.id == uid_website))
        ).scalar_one_or_none()
        if website is None:
            scan.status = ScanStatus.FAILED
            scan.error_message = "Website not found"
            scan.finished_at = datetime.now(timezone.utc)
            await session.commit()
            return

        scan.status = ScanStatus.CRAWLING
        scan.started_at = scan.started_at or datetime.now(timezone.utc)
        await session.commit()

        # Surface live crawl progress so the dashboard's "N pages" badge
        # isn't stuck at 0 for the whole crawl — throttled to ~1/sec since
        # the frontend polls at that cadence and a fresh session per write
        # avoids fighting the main `session` for the sqlite write lock.
        progress_state = {"last_write": 0.0, "last_count": -1}

        async def _report_progress(count: int) -> None:
            now = time.monotonic()
            if count == progress_state["last_count"] or now - progress_state["last_write"] < 1.0:
                return
            progress_state["last_write"] = now
            progress_state["last_count"] = count
            try:
                async with AsyncSessionLocal() as progress_session:
                    await progress_session.execute(
                        update(Scan).where(Scan.id == uid_scan).values(pages_crawled=count)
                    )
                    await progress_session.commit()
            except Exception as exc:
                logger.warning("Failed to persist crawl progress for scan %s: %s", scan_id, exc)

        try:
            config = dict(scan.config or {})
            config["website_id"] = str(website_id)
            result = await run_scan(str(scan_id), website.root_url, config, on_page_crawled=_report_progress)

            scan.status = ScanStatus.AUDITING
            await session.commit()

            await _persist(session, scan, website, result)
            scan.status = ScanStatus.COMPLETED
            scan.finished_at = datetime.now(timezone.utc)
            await session.commit()
            logger.info("Scan %s completed: %d pages, %d issues",
                        scan_id, result.pages_crawled, len(result.issues))

            # Fire monitoring alerts (best-effort; never fails the scan).
            try:
                from app.core.config import get_settings
                settings = get_settings()
                if settings.use_celery:
                    from app.workers.scheduled import evaluate_alerts
                    evaluate_alerts.delay(str(scan_id))
                else:
                    from app.monitoring.alerts import evaluate_scan_alerts
                    import asyncio
                    try:
                        loop = asyncio.get_running_loop()
                        loop.create_task(evaluate_scan_alerts(str(scan_id)))
                    except RuntimeError:
                        asyncio.run(evaluate_scan_alerts(str(scan_id)))
            except Exception as exc:
                logger.warning("Could not enqueue alert evaluation for %s: %s", scan_id, exc)
        except Exception as exc:
            await session.rollback()
            logger.exception("Scan %s failed", scan_id)
            # Re-fetch in the clean session state to mark failure.
            scan = (await session.execute(select(Scan).where(Scan.id == uid_scan))).scalar_one_or_none()
            if scan is not None:
                scan.status = ScanStatus.FAILED
                scan.error_message = str(exc)[:2000]
                scan.finished_at = datetime.now(timezone.utc)
                await session.commit()
            raise


@celery_app.task(name="app.workers.tasks.run_scan_job", bind=True, max_retries=0)
def run_scan_job(self, website_id: str, scan_id: str) -> str:
    asyncio.run(_execute_scan(website_id, scan_id))
    return scan_id
