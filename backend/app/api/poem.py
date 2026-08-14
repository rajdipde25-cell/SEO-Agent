"""POEM Router: manages Paid, Owned, and Earned Media entries."""

from __future__ import annotations

import logging
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.db import get_db
from app.api.deps import get_current_org_id
from app.models.hierarchy import Website, Project
from app.models.poem import POEMEntry
from app.schemas.poem import POEMEntryCreate, POEMEntryOut
from app.export.builders import build_poem_report

logger = logging.getLogger(__name__)
router = APIRouter(tags=["poem"])

@router.get("/websites/{website_id}/poem", response_model=List[POEMEntryOut])
async def list_website_poem_entries(
    website_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify website ownership
    stmt = select(Website).join(Project).where(
        Website.id == website_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Website not found or access denied."
        )

    # Fetch POEM entries
    entries_stmt = select(POEMEntry).where(POEMEntry.website_id == website_id).order_by(POEMEntry.created_at.desc())
    entries_result = await db.execute(entries_stmt)
    return list(entries_result.scalars().all())


@router.post("/websites/{website_id}/poem", response_model=POEMEntryOut, status_code=status.HTTP_201_CREATED)
async def create_website_poem_entry(
    website_id: uuid.UUID,
    entry_in: POEMEntryCreate,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify website ownership
    stmt = select(Website).join(Project).where(
        Website.id == website_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Website not found or access denied."
        )

    # Create manual POEM entry
    entry = POEMEntry(
        website_id=website_id,
        channel=entry_in.channel,
        source="manual",
        title=entry_in.title,
        description=entry_in.description,
        metrics=entry_in.metrics
    )
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return entry


@router.delete("/poem/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_poem_entry(
    entry_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify ownership of the website associated with this entry
    stmt = select(POEMEntry).join(Website).join(Project).where(
        POEMEntry.id == entry_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    entry = result.scalar_one_or_none()
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="POEM entry not found or access denied."
        )

    await db.delete(entry)
    await db.commit()


@router.get("/websites/{website_id}/download/poem")
async def download_website_poem_report(
    website_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify website ownership
    stmt = select(Website).join(Project).where(
        Website.id == website_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Website not found or access denied."
        )

    # Fetch POEM entries
    entries_stmt = select(POEMEntry).where(POEMEntry.website_id == website_id).order_by(POEMEntry.created_at.desc())
    entries_result = await db.execute(entries_stmt)
    entries = list(entries_result.scalars().all())

    # Map to dictionary list for report builder
    entries_data = []
    for e in entries:
        entries_data.append({
            "channel": e.channel.value if hasattr(e.channel, "value") else str(e.channel),
            "source": e.source.value if hasattr(e.source, "value") else str(e.source),
            "title": e.title,
            "description": e.description,
            "metrics": e.metrics
        })

    report_bytes = build_poem_report(entries_data)
    return Response(
        content=report_bytes,
        media_type="text/markdown",
        headers={
            "Content-Disposition": f"attachment; filename=website_{website_id}_poem_report.md"
        }
    )
