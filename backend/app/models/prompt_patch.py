"""Prompt Library (reusable AI coding-assistant templates) and
Patch Proposals (Auto-Fix Mode's "Git Patch (Beta)" output).

Patches are always review-only artifacts: nothing in this model or the
code that populates it ever commits, pushes, or merges on its own.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import PatchEventType, PatchGeneratedBy, PatchStatus, PromptTool
from app.models.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.issue import Issue


class PromptTemplate(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "prompt_templates"

    tool: Mapped[PromptTool] = mapped_column(SAEnum(PromptTool))
    category: Mapped[str] = mapped_column(String(64))  # audit category this template targets
    name: Mapped[str] = mapped_column(String(255))
    # Jinja2-style template body, e.g. "In {{ file_hint }}, fix {{ rule_title }} ..."
    template_body: Mapped[str] = mapped_column(Text)
    variables: Mapped[list[str]] = mapped_column(JSONB, default=list)
    version: Mapped[int] = mapped_column(Integer, default=1)
    is_active: Mapped[bool] = mapped_column(default=True)


class PatchProposal(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "patch_proposals"

    issue_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("issues.id"))
    tech_stack: Mapped[str] = mapped_column(String(64))
    diff_content: Mapped[str] = mapped_column(Text)  # unified diff, review-only
    status: Mapped[PatchStatus] = mapped_column(SAEnum(PatchStatus), default=PatchStatus.PROPOSED)
    generated_by: Mapped[PatchGeneratedBy] = mapped_column(SAEnum(PatchGeneratedBy))
    generator_rule_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # --- Closed-loop remediation fields ------------------------------------
    # Populated only when the source file was fetched from the connected repo
    # so Apply can commit a real, mergeable file. Null in guidance-only mode
    # (no VCS configured), which keeps Apply disabled on the frontend.
    file_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    file_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    commit_message: Mapped[str | None] = mapped_column(String(512), nullable=True)
    # Set once a draft PR/MR has been opened for this proposal.
    vcs_pr_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    issue: Mapped["Issue"] = relationship(back_populates="patch_proposals")
    events: Mapped[list["PatchEvent"]] = relationship(
        back_populates="proposal", cascade="all, delete-orphan"
    )


class PatchEvent(Base, UUIDPKMixin, TimestampMixin):
    """Append-only audit trail for the autonomous remediation pipeline: every
    propose / PR-open / failure is recorded so the whole closed loop is
    reviewable in the UI. Never mutated after creation."""

    __tablename__ = "patch_events"

    proposal_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patch_proposals.id"), nullable=True
    )
    issue_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("issues.id"))
    event_type: Mapped[PatchEventType] = mapped_column(SAEnum(PatchEventType))
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    vcs_pr_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    proposal: Mapped["PatchProposal | None"] = relationship(back_populates="events")
