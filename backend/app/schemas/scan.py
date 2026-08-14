from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.core.enums import ScanStatus, ScanTrigger
from app.schemas.common import ORMBase


class ScanCreate(BaseModel):
    website_id: uuid.UUID
    max_pages: int | None = Field(default=None, ge=1, le=5000)
    max_depth: int | None = Field(default=None, ge=1, le=20)
    include_competitors: bool = False


class ScanOut(ORMBase):
    id: uuid.UUID
    website_id: uuid.UUID
    status: ScanStatus
    trigger: ScanTrigger
    started_at: datetime | None
    finished_at: datetime | None
    pages_crawled: int
    error_message: str | None


class CategoryScoreOut(ORMBase):
    category: str
    score: float
    max_score: float
    scoring_breakdown: dict


class ActionPlanItemOut(ORMBase):
    id: uuid.UUID
    issue_id: uuid.UUID
    priority_rank: int
    priority_score: float
    effort: str
    quick_win: bool
