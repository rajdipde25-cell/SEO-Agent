from __future__ import annotations

import uuid
from datetime import datetime
from pydantic import BaseModel, Field

from app.core.enums import PatchGeneratedBy, PatchStatus
from app.schemas.common import ORMBase


class PatchProposalOut(ORMBase):
    id: uuid.UUID
    issue_id: uuid.UUID
    tech_stack: str
    diff_content: str
    status: PatchStatus
    generated_by: PatchGeneratedBy
    generator_rule_id: str | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class PatchProposalCreate(BaseModel):
    allow_ai: bool = True


class ApplyPatchRequest(BaseModel):
    file_path: str = Field(..., description="Target file path in the repository to modify, e.g. 'templates/head.html'")
    file_content: str = Field(..., description="The complete final text contents to write to the file.")
    commit_message: str = Field(..., description="Git commit message.")
    title: str = Field(..., description="Pull/Merge Request title.")
    body: str = Field(..., description="Pull/Merge Request explanation body.")
    branch_name: str | None = Field(default=None, description="Optional custom branch name. Defaults to 'seo-fix/<issue_id>_<timestamp>'.")
    default_branch: str = Field(default="main", description="The default repository branch to base from and merge into.")
