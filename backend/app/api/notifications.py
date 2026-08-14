"""Notifications Router: CRUD operations for alert rules and history logs."""

from __future__ import annotations

import logging
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select

from app.core.db import get_db
from app.api.deps import get_current_user, get_current_org_id
from app.models.identity import User
from app.models.hierarchy import Website, Project
from app.models.notification import NotificationRule, NotificationLog
from app.schemas.notification import NotificationRuleCreate, NotificationRuleOut, NotificationLogOut
from app.schemas.common import Page

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/notifications", tags=["notifications"])

@router.post("/rules", response_model=NotificationRuleOut, status_code=status.HTTP_201_CREATED)
async def create_rule(
    schema: NotificationRuleCreate,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify website ownership
    web_stmt = select(Website).join(Project).where(
        Website.id == schema.website_id,
        Project.organization_id == org_id
    )
    web_result = await db.execute(web_stmt)
    if not web_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Website not found or access denied."
        )

    rule = NotificationRule(
        website_id=schema.website_id,
        enabled=schema.enabled,
        schedule_cron=schema.schedule_cron,
        score_drop_threshold=schema.score_drop_threshold,
        critical_issue_alert=schema.critical_issue_alert,
        email_to=schema.email_to
    )
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    logger.info(f"Created Notification Rule {rule.id} for website {schema.website_id}")
    return rule

@router.get("/rules/website/{website_id}", response_model=List[NotificationRuleOut])
async def list_rules_for_website(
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

    stmt = select(NotificationRule).where(NotificationRule.website_id == website_id).limit(50)
    result = await db.execute(stmt)
    return list(result.scalars().all())

@router.put("/rules/{rule_id}", response_model=NotificationRuleOut)
async def update_rule(
    rule_id: uuid.UUID,
    schema: NotificationRuleCreate,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify ownership of the rule's website
    stmt = select(NotificationRule).join(Website).join(Project).where(
        NotificationRule.id == rule_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification rule not found or access denied."
        )

    rule.enabled = schema.enabled
    rule.schedule_cron = schema.schedule_cron
    rule.score_drop_threshold = schema.score_drop_threshold
    rule.critical_issue_alert = schema.critical_issue_alert
    rule.email_to = schema.email_to

    await db.commit()
    await db.refresh(rule)
    logger.info(f"Updated Notification Rule {rule_id}")
    return rule

@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rule(
    rule_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(NotificationRule).join(Website).join(Project).where(
        NotificationRule.id == rule_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification rule not found or access denied."
        )

    await db.delete(rule)
    await db.commit()
    logger.info(f"Deleted Notification Rule {rule_id}")

@router.get("/logs", response_model=Page[NotificationLogOut])
async def list_notification_logs(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    base = (
        select(NotificationLog)
        .join(NotificationRule)
        .join(Website)
        .join(Project)
        .where(Project.organization_id == org_id)
    )
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
    result = await db.execute(base.order_by(NotificationLog.id.desc()).limit(limit).offset(offset))
    return Page(items=list(result.scalars()), total=total, limit=limit, offset=offset)
