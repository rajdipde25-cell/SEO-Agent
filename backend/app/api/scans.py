"""Scans Router: manages scanning, status polling, and page details."""

from __future__ import annotations

import logging
import uuid
from typing import List
from datetime import datetime, timezone
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, Query, status, BackgroundTasks, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select

from app.core.db import get_db
from app.core.config import get_settings
from app.core.enums import ScanStatus, ScanTrigger
from app.api.deps import get_current_user, get_current_org_id
from app.models.identity import User
from app.models.hierarchy import Website, Project
from app.models.scan import Scan, Page as PageModel
from app.models.issue import CategoryScore, Issue, ActionPlanItem
from app.models.poem import POEMEntry
from app.export.builders import build_pdf, build_issues_csv
from app.schemas.scan import ScanCreate, ScanOut, CategoryScoreOut
from app.schemas.common import Page

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/scans", tags=["scans"])
settings = get_settings()

@router.post("/websites/{website_id}", response_model=ScanOut, status_code=status.HTTP_201_CREATED)
async def trigger_scan(
    website_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    schema: ScanCreate | None = None,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify website ownership
    web_stmt = select(Website).join(Project).where(
        Website.id == website_id,
        Project.organization_id == org_id
    )
    web_result = await db.execute(web_stmt)
    website = web_result.scalar_one_or_none()
    if not website:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Website not found or access denied."
        )

    # Prepare crawl config snapshot
    config_snap = {
        "max_pages": schema.max_pages if (schema and schema.max_pages) else settings.crawler_max_pages,
        "max_depth": schema.max_depth if (schema and schema.max_depth) else settings.crawler_max_depth,
        "include_competitors": schema.include_competitors if schema else False,
        "organization_id": str(org_id),
    }

    # Create scan row
    scan = Scan(
        website_id=website_id,
        status=ScanStatus.PENDING,
        trigger=ScanTrigger.MANUAL,
        started_at=datetime.now(timezone.utc),
        config=config_snap
    )
    db.add(scan)
    await db.commit()
    await db.refresh(scan)

    # Dispatch based on execution mode
    if settings.use_celery:
        try:
            from app.workers.tasks import run_scan_job
            run_scan_job.delay(str(website_id), str(scan.id))
            logger.info(f"Scan {scan.id} successfully queued via Celery for Website {website_id}")
        except Exception as e:
            logger.error(f"Failed to dispatch Celery task: {e}")
            scan.status = ScanStatus.FAILED
            scan.error_message = f"Celery dispatch failed: {e}"
            await db.commit()
    else:
        try:
            from app.workers.tasks import _execute_scan
            background_tasks.add_task(_execute_scan, str(website_id), str(scan.id))
            logger.info(f"Scan {scan.id} successfully queued via BackgroundTasks for Website {website_id}")
        except (ImportError, AttributeError) as e:
            logger.warning(
                f"Task module not fully implemented. Error: {e}. "
                f"Scan {scan.id} created as PENDING but not sent to background worker."
            )

    return scan

@router.get("/websites/{website_id}", response_model=Page[ScanOut])
async def list_website_scans(
    website_id: uuid.UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    # Verify website ownership
    web_stmt = select(Website).join(Project).where(
        Website.id == website_id,
        Project.organization_id == org_id,
    )
    web_result = await db.execute(web_stmt)
    if not web_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Website not found or access denied.",
        )

    base = select(Scan).where(Scan.website_id == website_id)
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
    result = await db.execute(base.order_by(Scan.created_at.desc()).limit(limit).offset(offset))
    return Page(items=list(result.scalars()), total=total, limit=limit, offset=offset)

@router.get("/{scan_id}", response_model=ScanOut)
async def get_scan(
    scan_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify scan ownership
    stmt = select(Scan).join(Website).join(Project).where(
        Scan.id == scan_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    scan = result.scalar_one_or_none()
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found or access denied."
        )
    return scan

@router.get("/{scan_id}/scores", response_model=List[CategoryScoreOut])
async def get_scan_category_scores(
    scan_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify scan ownership
    stmt = select(Scan).join(Website).join(Project).where(
        Scan.id == scan_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found or access denied."
        )

    score_stmt = select(CategoryScore).where(CategoryScore.scan_id == scan_id).limit(100)
    score_result = await db.execute(score_stmt)
    return list(score_result.scalars().all())

@router.get("/{scan_id}/geo-strategy")
async def get_geo_strategy(
    scan_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    """Generate and return the GEO / AI Search Readiness strategy for a scan."""
    # Verify scan ownership
    stmt = select(Scan).join(Website).join(Project).where(
        Scan.id == scan_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found or access denied."
        )

    # Fetch all GEO / AI Search Readiness issues for this scan
    geo_stmt = select(Issue).where(
        Issue.scan_id == scan_id,
        Issue.category == "GEO / AI Search Readiness"
    )
    geo_result = await db.execute(geo_stmt)
    geo_issues = list(geo_result.scalars().all())

    from app.ai.orchestrator import generate_geo_strategy
    strategy_text = await generate_geo_strategy(db, org_id, geo_issues)
    return {"strategy": strategy_text}


# --- Page Nodes / Graph Endpoints ---
class PageNodeOut(BaseModel):
    id: uuid.UUID
    url: str
    status_code: int | None
    depth: int
    is_orphan: bool
    link_graph_data: dict | None

    class Config:
        from_attributes = True

@router.get("/{scan_id}/pages", response_model=Page[PageNodeOut])
async def get_scan_pages(
    scan_id: uuid.UUID,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    # Verify scan ownership
    stmt = select(Scan).join(Website).join(Project).where(
        Scan.id == scan_id,
        Project.organization_id == org_id,
    )
    result = await db.execute(stmt)
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found or access denied.",
        )

    base = select(PageModel).where(PageModel.scan_id == scan_id)
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
    pages_result = await db.execute(base.limit(limit).offset(offset))
    return Page(items=list(pages_result.scalars()), total=total, limit=limit, offset=offset)


@router.get("/{scan_id}/download/pdf")
async def download_scan_pdf(
    scan_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify scan ownership & load scan
    stmt = select(Scan).join(Website).join(Project).where(
        Scan.id == scan_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    scan = result.scalar_one_or_none()
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found or access denied."
        )

    # Fetch website root_url directly to avoid lazy loading scan.website
    web_stmt = select(Website.root_url).where(Website.id == scan.website_id)
    web_result = await db.execute(web_stmt)
    root_url = web_result.scalar() or ""

    # Fetch category scores with breakdown
    score_stmt = select(CategoryScore).where(CategoryScore.scan_id == scan_id)
    score_result = await db.execute(score_stmt)
    scores = score_result.scalars().all()
    composite_scores = {s.category: int(s.score) for s in scores}
    scoring_breakdowns = {s.category: s.scoring_breakdown for s in scores if s.scoring_breakdown}

    # Fetch issues with action plan priority & effort
    issues_stmt = (
        select(Issue, ActionPlanItem.priority_rank, ActionPlanItem.effort, ActionPlanItem.quick_win)
        .outerjoin(ActionPlanItem, Issue.id == ActionPlanItem.issue_id)
        .where(Issue.scan_id == scan_id)
    )
    issues_result = await db.execute(issues_stmt)
    issues_data = issues_result.all()

    issues_list = []
    for issue, priority_rank, effort, quick_win in issues_data:
        issues_list.append({
            "rule_id": issue.rule_id,
            "category": issue.category,
            "severity": issue.severity.value if hasattr(issue.severity, "value") else str(issue.severity),
            "confidence_score": issue.confidence_score,
            "title": issue.title,
            "description": issue.description,
            "business_impact": issue.business_impact,
            "seo_impact": issue.seo_impact,
            "affected_urls": issue.affected_urls,
            "status": issue.status.value if hasattr(issue.status, "value") else str(issue.status),
            "google_doc_url": issue.google_doc_url,
            "implementation_guidance": issue.implementation_guidance,
            "tech_stack_guidance": issue.tech_stack_guidance,
            "evidence": issue.evidence,
            "priority_rank": priority_rank if priority_rank is not None else 9999,
            "effort": effort or "medium",
            "quick_win": quick_win or False,
        })

    # Fetch GEO strategy text for PDF
    geo_stmt = select(Issue).where(
        Issue.scan_id == scan_id,
        Issue.category == "GEO / AI Search Readiness"
    )
    geo_result = await db.execute(geo_stmt)
    geo_issues = list(geo_result.scalars().all())

    from app.ai.orchestrator import generate_geo_strategy
    geo_strategy_text = await generate_geo_strategy(db, org_id, geo_issues)

    # Prepare export dict
    scan_export = {
        "website": {
            "root_url": root_url
        },
        "scan_id": str(scan.id),
        "pages_crawled": scan.pages_crawled,
        "started_at": scan.started_at.isoformat() if scan.started_at else None,
        "finished_at": scan.finished_at.isoformat() if scan.finished_at else None,
        "composite_scores": composite_scores,
        "scoring_breakdowns": scoring_breakdowns,
        "issues": issues_list,
        "geo_strategy": geo_strategy_text,
    }

    # Fetch POEM entries for this website to include in PDF
    poem_stmt = select(POEMEntry).where(POEMEntry.website_id == scan.website_id).order_by(POEMEntry.created_at.desc())
    poem_result = await db.execute(poem_stmt)
    poem_entries_data = [
        {
            "channel": e.channel.value if hasattr(e.channel, "value") else str(e.channel),
            "source": e.source.value if hasattr(e.source, "value") else str(e.source),
            "title": e.title,
            "description": e.description,
            "metrics": e.metrics,
        }
        for e in poem_result.scalars().all()
    ]

    report_bytes = build_pdf(scan_export, poem_entries=poem_entries_data)

    # Check if weasyprint fallback (returns HTML string bytes starting with <!doctype)
    if report_bytes.startswith(b"<!doctype") or report_bytes.startswith(b"<!DOCTYPE"):
        return Response(
            content=report_bytes,
            media_type="text/html",
            headers={"Content-Disposition": f"attachment; filename=scan_{scan_id}_report.html"}
        )
    else:
        return Response(
            content=report_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=scan_{scan_id}_report.pdf"}
        )


@router.get("/{scan_id}/download/csv")
async def download_scan_csv(
    scan_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify scan ownership
    stmt = select(Scan).join(Website).join(Project).where(
        Scan.id == scan_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found or access denied."
        )

    # Fetch issues
    issues_stmt = select(Issue).where(Issue.scan_id == scan_id)
    issues_result = await db.execute(issues_stmt)
    issues = issues_result.scalars().all()

    issues_list = []
    for issue in issues:
        issues_list.append({
            "rule_id": issue.rule_id,
            "category": issue.category,
            "severity": issue.severity.value if hasattr(issue.severity, "value") else str(issue.severity),
            "confidence_score": issue.confidence_score,
            "title": issue.title,
            "business_impact": issue.business_impact,
            "seo_impact": issue.seo_impact,
            "affected_urls": issue.affected_urls,
            "status": issue.status.value if hasattr(issue.status, "value") else str(issue.status),
            "google_doc_url": issue.google_doc_url,
        })

    csv_bytes = build_issues_csv(issues_list)
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=scan_{scan_id}_report.csv"}
    )
