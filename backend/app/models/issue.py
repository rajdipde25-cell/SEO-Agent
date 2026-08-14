"""The Issue model — the persisted form of app.audits.base.Issue.

Every audit plugin, regardless of category, produces objects that get
persisted through this exact shape. Nothing downstream (scoring, action
plan, exports, AI prompts, patches) is allowed to bypass it.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Enum as SAEnum
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import ArtifactType, IssueStatus, Severity
from app.models.base import Base, TimestampMixin, UUIDPKMixin, utcnow, StringArray, JsonBVariant

if TYPE_CHECKING:
    from app.models.scan import Scan


class Issue(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "issues"

    scan_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("scans.id"))

    # Identity of the check that produced this issue
    rule_id: Mapped[str] = mapped_column(String(128), index=True)
    category: Mapped[str] = mapped_column(String(64), index=True)
    plugin_id: Mapped[str] = mapped_column(String(128))

    title: Mapped[str] = mapped_column(String(512))
    description: Mapped[str] = mapped_column(Text)

    # Evidence: list of {"description": str, "snippet": str|None, "raw_data": dict|None,
    #                     "artifact_id": uuid|None}
    evidence: Mapped[list[dict]] = mapped_column(JsonBVariant, default=list)
    affected_urls: Mapped[list[str]] = mapped_column(StringArray, default=list)

    severity: Mapped[Severity] = mapped_column(SAEnum(Severity))
    business_impact: Mapped[str] = mapped_column(Text)
    seo_impact: Mapped[str] = mapped_column(Text)
    # 1.0 = deterministic rule-based check; lower = heuristic/proxy signal.
    # Anything below 0.7 MUST be surfaced in the UI as "heuristic proxy, not verified".
    confidence_score: Mapped[float] = mapped_column(Float)

    google_doc_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    implementation_guidance: Mapped[str] = mapped_column(Text)
    # {"nextjs": "...", "wordpress": "...", "shopify": "...", "webflow": "...", "manual": "..."}
    tech_stack_guidance: Mapped[dict] = mapped_column(JSONB, default=dict)
    ai_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[IssueStatus] = mapped_column(SAEnum(IssueStatus), default=IssueStatus.OPEN)

    scan: Mapped["Scan"] = relationship(back_populates="issues")
    status_history: Mapped[list["IssueStatusHistory"]] = relationship(
        back_populates="issue", cascade="all, delete-orphan"
    )
    evidence_artifacts: Mapped[list["EvidenceArtifact"]] = relationship(back_populates="issue")
    patch_proposals: Mapped[list["PatchProposal"]] = relationship(back_populates="issue")  # noqa: F821


class IssueStatusHistory(Base, UUIDPKMixin):
    __tablename__ = "issue_status_history"

    issue_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("issues.id"))
    from_status: Mapped[IssueStatus | None] = mapped_column(SAEnum(IssueStatus), nullable=True)
    to_status: Mapped[IssueStatus] = mapped_column(SAEnum(IssueStatus))
    changed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    issue: Mapped["Issue"] = relationship(back_populates="status_history")


class EvidenceArtifact(Base, UUIDPKMixin, TimestampMixin):
    """Raw proof backing an Issue (or a whole scan) so every claim is auditable."""

    __tablename__ = "evidence_artifacts"

    scan_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("scans.id"))
    issue_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("issues.id"), nullable=True
    )
    page_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    artifact_type: Mapped[ArtifactType] = mapped_column(SAEnum(ArtifactType))
    storage_path: Mapped[str] = mapped_column(String(1024))
    content_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    issue: Mapped["Issue | None"] = relationship(back_populates="evidence_artifacts")


class CategoryScore(Base, UUIDPKMixin):
    __tablename__ = "category_scores"

    scan_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("scans.id"))
    category: Mapped[str] = mapped_column(String(64))
    score: Mapped[float] = mapped_column(Float)
    max_score: Mapped[float] = mapped_column(Float, default=100.0)
    # Transparent breakdown: which deductions produced this score
    scoring_breakdown: Mapped[dict] = mapped_column(JSONB, default=dict)

    scan: Mapped["Scan"] = relationship(back_populates="category_scores")


class ActionPlanItem(Base, UUIDPKMixin):
    __tablename__ = "action_plan_items"

    scan_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("scans.id"))
    issue_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("issues.id"))
    priority_rank: Mapped[int] = mapped_column(Integer)
    priority_score: Mapped[float] = mapped_column(Float)
    effort: Mapped[str] = mapped_column(String(32))  # low | medium | high
    quick_win: Mapped[bool] = mapped_column(default=False)

    scan: Mapped["Scan"] = relationship(back_populates="action_plan_items")
