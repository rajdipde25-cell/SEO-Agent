"""Universal LLM Gateway persistence: provider configs (any OpenAI-compatible,
Anthropic-compatible, MCP, or fully custom endpoint), per-task routing
assignments, and usage/cost logging.

The audit engine never imports from this module directly — only app.ai.*
does. Absence of any row here must never break a scan.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum as SAEnum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import AIApiFormat, AIRoutingMode
from app.models.base import Base, TimestampMixin, UUIDPKMixin, utcnow

if TYPE_CHECKING:
    from app.models.identity import Organization


class AIProviderConfig(Base, UUIDPKMixin, TimestampMixin):
    """One connected AI provider/gateway. Covers official APIs (Anthropic,
    OpenAI, Gemini via OpenAI-compat shim, etc.) and any self-hosted or
    third-party OpenAI-/Anthropic-compatible endpoint, plus MCP servers.
    """

    __tablename__ = "ai_provider_configs"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id")
    )
    name: Mapped[str] = mapped_column(String(255))
    api_format: Mapped[AIApiFormat] = mapped_column(SAEnum(AIApiFormat))
    base_url: Mapped[str] = mapped_column(String(1024))
    # Encrypted at rest via app.core.security.encrypt/decrypt (Fernet, keyed off SECRET_KEY)
    api_key_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    model: Mapped[str] = mapped_column(String(255))
    extra_headers: Mapped[dict] = mapped_column(JSONB, default=dict)
    timeout_s: Mapped[int] = mapped_column(Integer, default=60)

    temperature: Mapped[float | None] = mapped_column(Float, nullable=True)
    top_p: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # For custom.py's request/response field mapping when api_format == CUSTOM
    custom_request_template: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    custom_response_text_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    custom_response_usage_path: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Advertised/probed capabilities — see app.ai.providers.capabilities.Capabilities
    capabilities: Mapped[dict] = mapped_column(JSONB, default=dict)
    cost_tier: Mapped[int] = mapped_column(Integer, default=2)  # 1=cheap .. 5=expensive

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_health_check_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_health_check_ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    organization: Mapped["Organization"] = relationship()


class AITaskAssignment(Base, UUIDPKMixin, TimestampMixin):
    """Maps a task type to a routing strategy: auto (capability router decides),
    pinned (always this one provider), or priority (ordered fallback list).
    """

    __tablename__ = "ai_task_assignments"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id")
    )
    task_type: Mapped[str] = mapped_column(String(64))
    routing_mode: Mapped[AIRoutingMode] = mapped_column(SAEnum(AIRoutingMode), default=AIRoutingMode.AUTO)
    # Ordered list of AIProviderConfig ids; meaning depends on routing_mode:
    #  - pinned: first id is the only one used
    #  - priority: tried in order until one succeeds
    #  - auto: used only as a tiebreak/preference hint for the capability router
    provider_config_ids: Mapped[list[str]] = mapped_column(JSONB, default=list)


class AIProviderUsageLog(Base, UUIDPKMixin):
    __tablename__ = "ai_provider_usage_logs"

    provider_config_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ai_provider_configs.id")
    )
    task_type: Mapped[str] = mapped_column(String(64))
    tokens_in: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_out: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_estimate_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
