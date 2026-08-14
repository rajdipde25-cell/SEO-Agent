from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.core.enums import IssueStatus, Severity
from app.schemas.common import ORMBase


class EvidenceOut(BaseModel):
    description: str
    snippet: str | None = None
    raw_data: dict | None = None
    artifact_id: str | None = None
    source_url: str | None = None


class IssueOut(ORMBase):
    id: uuid.UUID
    scan_id: uuid.UUID
    rule_id: str
    category: str
    plugin_id: str
    title: str
    description: str
    evidence: list[dict]
    affected_urls: list[str]
    severity: Severity
    business_impact: str
    seo_impact: str
    confidence_score: float
    google_doc_url: str | None
    implementation_guidance: str
    tech_stack_guidance: dict
    ai_prompt: str | None
    status: IssueStatus
    created_at: datetime
    updated_at: datetime


class IssueStatusUpdate(BaseModel):
    status: IssueStatus
    note: str | None = Field(default=None, max_length=2000)
