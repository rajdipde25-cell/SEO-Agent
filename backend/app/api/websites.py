"""Websites Router: manages projects, websites, and competitor sites."""

from __future__ import annotations

import logging
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.db import get_db
from app.api.deps import get_current_user, get_current_org_id
from app.models.identity import User
from app.models.hierarchy import Project, Website, CompetitorSite
from app.schemas.hierarchy import (
    ProjectOut,
    WebsiteCreate, WebsiteOut,
    CompetitorSiteOut
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/websites", tags=["websites"])

# --- Project Endpoints ---
@router.post("/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def create_project(
    name: str = Query(min_length=1, max_length=200),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    project = Project(organization_id=org_id, name=name)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project

@router.get("/projects", response_model=List[ProjectOut])
async def list_projects(
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Project).where(Project.organization_id == org_id).limit(200)
    result = await db.execute(stmt)
    return list(result.scalars().all())

# --- Website Endpoints ---
@router.post("/", response_model=WebsiteOut, status_code=status.HTTP_201_CREATED)
async def create_website(
    schema: WebsiteCreate,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify project belongs to current org
    proj_stmt = select(Project).where(Project.id == schema.project_id, Project.organization_id == org_id)
    proj_result = await db.execute(proj_stmt)
    project = proj_result.scalar_one_or_none()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Project does not belong to your organization."
        )

    website = Website(
        project_id=schema.project_id,
        name=schema.name,
        root_url=schema.root_url,
        vcs_repo=schema.vcs_repo
    )
    db.add(website)
    await db.commit()
    await db.refresh(website)
    return website

@router.get("/", response_model=List[WebsiteOut])
async def list_websites(
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Website).join(Project).where(Project.organization_id == org_id).limit(200)
    result = await db.execute(stmt)
    return list(result.scalars().all())

@router.get("/{website_id}", response_model=WebsiteOut)
async def get_website(
    website_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Website).join(Project).where(
        Website.id == website_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    website = result.scalar_one_or_none()
    if not website:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Website not found or access denied."
        )
    return website

@router.delete("/{website_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_website(
    website_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Website).join(Project).where(
        Website.id == website_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    website = result.scalar_one_or_none()
    if not website:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Website not found or access denied."
        )
    await db.delete(website)
    await db.commit()

# --- Competitor Site Endpoints ---
@router.post("/{website_id}/competitors", response_model=CompetitorSiteOut, status_code=status.HTTP_201_CREATED)
async def add_competitor(
    website_id: uuid.UUID,
    competitor_url: str = Query(min_length=1, max_length=2048),
    label: str | None = Query(default=None, max_length=200),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    if not competitor_url.startswith("http://") and not competitor_url.startswith("https://"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="competitor_url must start with http:// or https://"
        )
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

    competitor = CompetitorSite(
        website_id=website_id,
        competitor_url=competitor_url,
        label=label
    )
    db.add(competitor)
    await db.commit()
    await db.refresh(competitor)
    return competitor

@router.get("/{website_id}/competitors", response_model=List[CompetitorSiteOut])
async def list_competitors(
    website_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify website ownership
    web_stmt = select(Website).join(Project).where(
        Website.id == website_id,
        Project.organization_id == org_id
    )
    web_result = await db.execute(web_stmt)
    if not web_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Website not found or access denied."
        )

    stmt = select(CompetitorSite).where(CompetitorSite.website_id == website_id).limit(100)
    result = await db.execute(stmt)
    return list(result.scalars().all())

@router.delete("/competitors/{competitor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_competitor(
    competitor_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify competitor ownership by checking linked website and project org
    stmt = select(CompetitorSite).join(Website).join(Project).where(
        CompetitorSite.id == competitor_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    competitor = result.scalar_one_or_none()
    if not competitor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competitor site not found or access denied."
        )
    await db.delete(competitor)
    await db.commit()
