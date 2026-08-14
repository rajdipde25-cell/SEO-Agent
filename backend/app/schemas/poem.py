from __future__ import annotations

import uuid
from datetime import datetime
from pydantic import BaseModel
from app.core.enums import POEMChannel, POEMSource
from app.schemas.common import ORMBase

class POEMEntryCreate(BaseModel):
    channel: POEMChannel
    title: str
    description: str | None = None
    metrics: dict = {}

class POEMEntryOut(ORMBase):
    id: uuid.UUID
    website_id: uuid.UUID
    channel: POEMChannel
    source: POEMSource
    title: str
    description: str | None
    metrics: dict
    created_at: datetime
    updated_at: datetime
