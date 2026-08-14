"""Project -> Website -> CompetitorSite. Scan lives in models/scan.py."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.identity import Organization
    from app.models.scan import Scan
    from app.models.poem import POEMEntry
    from app.models.notification import NotificationRule
    from app.models.analytics import (
        BacklinkRecord,
        DomainMetric,
        KeywordPositionHistory,
        KeywordRanking,
    )


class Project(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "projects"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id")
    )
    name: Mapped[str] = mapped_column(String(255))

    organization: Mapped["Organization"] = relationship(back_populates="projects")
    websites: Mapped[list["Website"]] = relationship(back_populates="project")


class Website(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "websites"

    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id"))
    name: Mapped[str] = mapped_column(String(255))
    root_url: Mapped[str] = mapped_column(String(2048))
    # VCS repository path, e.g. "owner/repo" or "group/project"
    vcs_repo: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Populated by app.detectors.tech_stack — {"primary": "nextjs", "signals": [...], "confidence": 0.9}
    detected_tech_stack: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    project: Mapped["Project"] = relationship(back_populates="websites")
    scans: Mapped[list["Scan"]] = relationship(
        back_populates="website", cascade="all, delete-orphan"
    )
    competitors: Mapped[list["CompetitorSite"]] = relationship(
        back_populates="website", cascade="all, delete-orphan"
    )
    poem_entries: Mapped[list["POEMEntry"]] = relationship(
        back_populates="website", cascade="all, delete-orphan"
    )
    notification_rules: Mapped[list["NotificationRule"]] = relationship(
        cascade="all, delete-orphan"
    )
    keyword_rankings: Mapped[list["KeywordRanking"]] = relationship(
        back_populates="website", cascade="all, delete-orphan"
    )
    backlink_records: Mapped[list["BacklinkRecord"]] = relationship(
        back_populates="website", cascade="all, delete-orphan"
    )
    domain_metrics: Mapped[list["DomainMetric"]] = relationship(
        back_populates="website", cascade="all, delete-orphan"
    )
    keyword_position_history: Mapped[list["KeywordPositionHistory"]] = relationship(
        back_populates="website", cascade="all, delete-orphan"
    )


class CompetitorSite(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "competitor_sites"

    website_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("websites.id"))
    competitor_url: Mapped[str] = mapped_column(String(2048))
    label: Mapped[str | None] = mapped_column(String(255), nullable=True)

    website: Mapped["Website"] = relationship(back_populates="competitors")
