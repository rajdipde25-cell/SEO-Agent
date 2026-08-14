from __future__ import annotations

import uuid
from datetime import datetime
from pydantic import BaseModel, EmailStr
from app.schemas.common import ORMBase


class NotificationRuleCreate(BaseModel):
  website_id: uuid.UUID
  enabled: bool = True
  schedule_cron: str | None = None
  score_drop_threshold: float | None = None
  critical_issue_alert: bool = True
  email_to: list[EmailStr] = []


class NotificationRuleOut(ORMBase):
  id: uuid.UUID
  website_id: uuid.UUID
  enabled: bool
  schedule_cron: str | None
  score_drop_threshold: float | None
  critical_issue_alert: bool
  email_to: list[str]
  created_at: datetime
  updated_at: datetime


class NotificationLogOut(ORMBase):
  id: uuid.UUID
  rule_id: uuid.UUID
  scan_id: uuid.UUID | None
  channel: str
  status: str
  detail: dict
  sent_at: datetime | None
