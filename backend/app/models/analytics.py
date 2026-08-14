"""Native SEO analytics: keyword rankings, backlinks, and domain-level
metrics sourced from DataForSEO. See app.native_seo for the fetch/upsert
logic that populates these tables.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPKMixin, utcnow

if TYPE_CHECKING:
    from app.models.hierarchy import Website


class KeywordRanking(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "keyword_rankings"

    website_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("websites.id"))
    keyword: Mapped[str] = mapped_column(String(512))
    position: Mapped[int] = mapped_column(Integer)  # SERP rank, 1-100
    search_volume: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cpc: Mapped[float | None] = mapped_column(Float, nullable=True)
    url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    serp_features: Mapped[list] = mapped_column(JSONB, default=list)

    website: Mapped["Website"] = relationship(back_populates="keyword_rankings")


class BacklinkRecord(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "backlink_records"

    website_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("websites.id"))
    source_url: Mapped[str] = mapped_column(String(2048))
    target_url: Mapped[str] = mapped_column(String(2048))
    anchor_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    domain_rating: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_dofollow: Mapped[bool] = mapped_column(Boolean, default=True)

    website: Mapped["Website"] = relationship(back_populates="backlink_records")


class KeywordPositionHistory(Base, UUIDPKMixin, TimestampMixin):
    """One row per keyword per snapshot (a new row is inserted on every
    sync, never updated in place), so /analytics/{id}/keywords/{keyword}/history
    can chart position over time. Populated alongside KeywordRanking's
    upsert-in-place row by fetch_keyword_rankings."""

    __tablename__ = "keyword_position_history"
    __table_args__ = (
        Index(
            "ix_keyword_position_history_website_keyword_snapshot",
            "website_id",
            "keyword",
            "snapshot_at",
        ),
    )

    website_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("websites.id"))
    keyword: Mapped[str] = mapped_column(String(512))
    position: Mapped[int] = mapped_column(Integer)
    search_volume: Mapped[int | None] = mapped_column(Integer, nullable=True)
    snapshot_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    website: Mapped["Website"] = relationship(back_populates="keyword_position_history")


class DomainMetric(Base, UUIDPKMixin, TimestampMixin):
    """One row per snapshot (a new row is inserted on every refresh, never
    updated in place), so a website accumulates a history of snapshots that
    /analytics/{id}/history can chart as trend lines. The latest row (by
    snapshot_at) is what /analytics/{id}/overview returns."""

    __tablename__ = "domain_metrics"
    __table_args__ = (Index("ix_domain_metrics_website_snapshot", "website_id", "snapshot_at"),)

    website_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("websites.id"))
    authority_score: Mapped[float | None] = mapped_column(Float, nullable=True)  # 0-100
    organic_keywords_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    organic_traffic_est: Mapped[float | None] = mapped_column(Float, nullable=True)
    referring_domains: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_backlinks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    snapshot_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    website: Mapped["Website"] = relationship(back_populates="domain_metrics")
