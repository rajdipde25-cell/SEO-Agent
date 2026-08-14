"""A Scan is one crawl+audit run of a Website. Page is one crawled URL within it."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Enum as SAEnum
from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import ScanStatus, ScanTrigger
from app.models.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.hierarchy import Website
    from app.models.issue import ActionPlanItem, CategoryScore, Issue


class Scan(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "scans"

    website_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("websites.id"))
    status: Mapped[ScanStatus] = mapped_column(SAEnum(ScanStatus), default=ScanStatus.PENDING)
    trigger: Mapped[ScanTrigger] = mapped_column(SAEnum(ScanTrigger), default=ScanTrigger.MANUAL)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    pages_crawled: Mapped[int] = mapped_column(Integer, default=0)
    # Crawl config snapshot used for this run (max_pages, max_depth, competitor urls, etc.)
    config: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(2048), nullable=True)

    website: Mapped["Website"] = relationship(back_populates="scans")
    pages: Mapped[list["Page"]] = relationship(back_populates="scan", cascade="all, delete-orphan")
    issues: Mapped[list["Issue"]] = relationship(back_populates="scan", cascade="all, delete-orphan")
    category_scores: Mapped[list["CategoryScore"]] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )
    action_plan_items: Mapped[list["ActionPlanItem"]] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )


class Page(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "pages"

    scan_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("scans.id"))
    url: Mapped[str] = mapped_column(String(2048), index=True)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    depth: Mapped[int] = mapped_column(Integer, default=0)
    discovered_via: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    is_orphan: Mapped[bool] = mapped_column(default=False)
    rendered: Mapped[bool] = mapped_column(default=False)
    # in-degree/out-degree/anchor texts populated by engine.graph_builder
    link_graph_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    scan: Mapped["Scan"] = relationship(back_populates="pages")
