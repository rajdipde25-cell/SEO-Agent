"""Paid / Owned / Earned Media tracking — the real POEM framework.

Distinct from the deterministic Issue model: Owned can be auto-populated from
our own crawl+audit data (e.g. content quality, SEO health of owned assets);
Paid and Earned start as manual entries and are auto-enhanced later if the
user configures Ahrefs/Semrush/Ads-platform API keys via integrations/.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import POEMChannel, POEMSource
from app.models.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.hierarchy import Website


class POEMEntry(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "poem_entries"

    website_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("websites.id"))
    channel: Mapped[POEMChannel] = mapped_column(SAEnum(POEMChannel))
    source: Mapped[POEMSource] = mapped_column(SAEnum(POEMSource), default=POEMSource.MANUAL)

    title: Mapped[str] = mapped_column(String(512))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Examples:
    #  paid:   {"platform": "google_ads", "campaign": "...", "spend": 1200, "conversions": 34}
    #  owned:  {"asset": "blog", "seo_health_score": 78, "linked_scan_id": "..."}
    #  earned: {"backlinks": 412, "referring_domains": 87, "brand_mentions": 12, "avg_review_rating": 4.6}
    metrics: Mapped[dict] = mapped_column(JSONB, default=dict)

    website: Mapped["Website"] = relationship(back_populates="poem_entries")
