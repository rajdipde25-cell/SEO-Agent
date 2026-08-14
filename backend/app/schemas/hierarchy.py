from __future__ import annotations

import uuid

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import ORMBase


def _validate_http_url(value: str) -> str:
    if not value.startswith("http://") and not value.startswith("https://"):
        raise ValueError("URL must start with http:// or https://")
    return value


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class OrganizationOut(ORMBase):
    id: uuid.UUID
    name: str


class ProjectCreate(BaseModel):
    organization_id: uuid.UUID
    name: str = Field(min_length=1, max_length=200)


class ProjectOut(ORMBase):
    id: uuid.UUID
    organization_id: uuid.UUID
    name: str


class WebsiteCreate(BaseModel):
    project_id: uuid.UUID
    name: str = Field(min_length=1, max_length=200)
    root_url: str = Field(min_length=1, max_length=2048)
    vcs_repo: str | None = Field(default=None, max_length=255, description="VCS repository, e.g. 'owner/repo'")

    _validate_root_url = field_validator("root_url")(_validate_http_url)


class WebsiteOut(ORMBase):
    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    root_url: str
    vcs_repo: str | None = None
    detected_tech_stack: dict | None = None


class CompetitorSiteCreate(BaseModel):
    website_id: uuid.UUID
    competitor_url: str = Field(min_length=1, max_length=2048)
    label: str | None = Field(default=None, max_length=200)

    _validate_competitor_url = field_validator("competitor_url")(_validate_http_url)


class CompetitorSiteOut(ORMBase):
    id: uuid.UUID
    website_id: uuid.UUID
    competitor_url: str
    label: str | None = None
