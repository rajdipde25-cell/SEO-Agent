"""Monitoring: scheduled scans, score-drop / critical-issue alert rules, and
the log of notifications actually sent.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin, UUIDPKMixin, StringArray

if TYPE_CHECKING:
    from app.models.hierarchy import Website


class NotificationRule(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "notification_rules"

    website_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("websites.id"))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    # Celery Beat schedule, e.g. "0 6 * * 1" for weekly Monday 6am
    schedule_cron: Mapped[str | None] = mapped_column(String(64), nullable=True)

    score_drop_threshold: Mapped[float | None] = mapped_column(Float, nullable=True)
    critical_issue_alert: Mapped[bool] = mapped_column(Boolean, default=True)
    email_to: Mapped[list[str]] = mapped_column(StringArray, default=list)

    website: Mapped["Website"] = relationship()


class NotificationLog(Base, UUIDPKMixin):
    __tablename__ = "notification_logs"

    rule_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("notification_rules.id")
    )
    scan_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("scans.id"), nullable=True
    )
    channel: Mapped[str] = mapped_column(String(32))  # "email" | "in_dashboard"
    status: Mapped[str] = mapped_column(String(32))  # "sent" | "failed" | "skipped_unconfigured"
    detail: Mapped[dict] = mapped_column(JSONB, default=dict)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
