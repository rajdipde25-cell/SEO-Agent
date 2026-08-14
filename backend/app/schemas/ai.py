from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.core.enums import AIApiFormat, AIRoutingMode
from app.schemas.common import ORMBase


class AIProviderConfigCreate(BaseModel):
    name: str
    api_format: AIApiFormat
    base_url: str
    api_key: str | None = None  # plaintext in-transit only; encrypted before storage
    model: str
    extra_headers: dict = {}
    timeout_s: int = 60
    temperature: float | None = None
    top_p: float | None = None
    max_tokens: int | None = None
    custom_request_template: dict | None = None
    custom_response_text_path: str | None = None
    custom_response_usage_path: str | None = None
    # User-declared capabilities; auto-probing may refine these after save.
    capabilities: dict = {}
    cost_tier: int = 2


class AIProviderConfigOut(ORMBase):
    id: uuid.UUID
    name: str
    api_format: AIApiFormat
    base_url: str
    model: str
    timeout_s: int
    capabilities: dict
    cost_tier: int
    is_active: bool
    last_health_check_at: datetime | None
    last_health_check_ok: bool | None


class AIProviderTestResult(BaseModel):
    ok: bool
    latency_ms: int | None = None
    error: str | None = None
    sample_response: str | None = None
    discovered_models: list[str] = []


class AITaskAssignmentUpsert(BaseModel):
    task_type: str
    routing_mode: AIRoutingMode = AIRoutingMode.AUTO
    provider_config_ids: list[uuid.UUID] = []


class AITaskAssignmentOut(ORMBase):
    id: uuid.UUID
    task_type: str
    routing_mode: AIRoutingMode
    provider_config_ids: list[str]


class AIProviderProbeRequest(BaseModel):
    base_url: str
    api_key: str | None = None


class AIProviderProbeResponse(BaseModel):
    name: str
    api_format: str
    model: str
    cost_tier: int
    max_context_tokens: int
    capabilities: dict
