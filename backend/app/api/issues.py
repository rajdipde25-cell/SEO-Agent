"""Issues Router: manages SEO issues and status lifecycle."""

from __future__ import annotations

import logging
import uuid
from typing import List
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select

from app.core.db import get_db
from app.core.enums import ArtifactType, IssueStatus, PatchStatus
from app.api.deps import get_current_user, get_current_org_id
from app.models.identity import User
from app.models.scan import Scan
from app.models.hierarchy import Website, Project
from app.models.issue import EvidenceArtifact, Issue, IssueStatusHistory
from app.models.prompt_patch import PatchProposal
from app.schemas.issue import IssueOut, IssueStatusUpdate
from app.schemas.common import Page
from app.schemas.patch import PatchProposalOut, PatchProposalCreate, ApplyPatchRequest
from app.integrations.vcs import GitHubIntegration, GitLabIntegration

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/issues", tags=["issues"])

@router.get("/", response_model=Page[IssueOut])
async def list_issues(
    website_id: uuid.UUID | None = None,
    scan_id: uuid.UUID | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    if scan_id:
        base = select(Issue).join(Scan).join(Website).join(Project).where(
            Issue.scan_id == scan_id, Project.organization_id == org_id
        )
    elif website_id:
        base = select(Issue).join(Scan).join(Website).join(Project).where(
            Website.id == website_id, Project.organization_id == org_id
        )
    else:
        base = select(Issue).join(Scan).join(Website).join(Project).where(
            Project.organization_id == org_id
        )

    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
    result = await db.execute(
        base.order_by(Issue.created_at.desc(), Issue.confidence_score.desc())
            .limit(limit)
            .offset(offset)
    )
    return Page(items=list(result.scalars()), total=total, limit=limit, offset=offset)

@router.get("/scans/{scan_id}", response_model=Page[IssueOut])
async def list_scan_issues(
    scan_id: uuid.UUID,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db),
):
    # Verify scan ownership
    scan_stmt = select(Scan).join(Website).join(Project).where(
        Scan.id == scan_id,
        Project.organization_id == org_id,
    )
    scan_result = await db.execute(scan_stmt)
    if not scan_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found or access denied.",
        )

    base = select(Issue).where(Issue.scan_id == scan_id)
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
    result = await db.execute(
        base.order_by(Issue.severity.desc(), Issue.confidence_score.desc())
            .limit(limit)
            .offset(offset)
    )
    return Page(items=list(result.scalars()), total=total, limit=limit, offset=offset)

@router.get("/{issue_id}", response_model=IssueOut)
async def get_issue(
    issue_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify issue ownership
    stmt = select(Issue).join(Scan).join(Website).join(Project).where(
        Issue.id == issue_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    issue = result.scalar_one_or_none()
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found or access denied."
        )
    return issue

@router.patch("/{issue_id}/status", response_model=IssueOut)
async def update_issue_status(
    issue_id: uuid.UUID,
    schema: IssueStatusUpdate,
    current_user: User = Depends(get_current_user),
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    # Verify issue ownership
    stmt = select(Issue).join(Scan).join(Website).join(Project).where(
        Issue.id == issue_id,
        Project.organization_id == org_id
    )
    result = await db.execute(stmt)
    issue = result.scalar_one_or_none()
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found or access denied."
        )

    from_status = issue.status
    to_status = schema.status

    if from_status != to_status:
        # Update issue status
        issue.status = to_status
        
        # Log to IssueStatusHistory
        history = IssueStatusHistory(
            issue_id=issue_id,
            from_status=from_status,
            to_status=to_status,
            changed_by_user_id=current_user.id,
            note=schema.note,
            changed_at=datetime.now(timezone.utc)
        )
        db.add(history)
        await db.commit()
        await db.refresh(issue)
        logger.info(f"Updated status of issue {issue_id} from {from_status} to {to_status} by User {current_user.email}")
    
    return issue


async def _load_page_source_for_issue(db: AsyncSession, issue: Issue) -> tuple[str | None, str | None]:
    """Fetch the crawled HTML snapshot backing an issue so the patch agent can
    diff against real source instead of guessing.

    Returns (file_path, file_content) or (None, None) if no snapshot is stored.
    The engine persists one HTML_SNAPSHOT EvidenceArtifact per crawled page,
    keyed by page_url; we match it to the issue's affected URL.
    """
    affected = list(issue.affected_urls or [])
    if not affected:
        return None, None

    # Prefer an artifact whose page_url exactly matches an affected URL; fall
    # back to any HTML snapshot for the same scan (single-page sites, redirects).
    stmt = (
        select(EvidenceArtifact)
        .where(
            EvidenceArtifact.scan_id == issue.scan_id,
            EvidenceArtifact.artifact_type == ArtifactType.HTML_SNAPSHOT,
        )
    )
    artifacts = list((await db.execute(stmt)).scalars())
    if not artifacts:
        return None, None

    chosen = next((a for a in artifacts if a.page_url in affected), None) or artifacts[0]

    content = _read_artifact_content(chosen.storage_path)
    if content is None or not content.strip():
        return None, None
    return (chosen.page_url or affected[0]), content


def _read_artifact_content(storage_path: str) -> str | None:
    """Read an artifact's bytes as text, tolerant of a relocated evidence root.

    Historical rows store an absolute ``local:<abs>`` path baked in at write
    time. If the project directory later moves, that path is stale even though
    the file exists under the current evidence root. The storage key
    (``scans/<id>/<type>/<hash>.<ext>``) is stable, so on a miss we re-root it
    under the configured ``evidence_local_path`` and retry.
    """
    from app.evidence_store.store import EvidenceStore

    store = EvidenceStore()
    try:
        return store.read(storage_path).decode("utf-8", errors="replace")
    except Exception:
        pass  # fall through to relocation attempt

    marker = "scans/"
    raw = storage_path.removeprefix("local:").replace("\\", "/")
    idx = raw.find(marker)
    if idx == -1:
        logger.warning("HTML snapshot unreadable and un-relocatable: %s", storage_path)
        return None

    from pathlib import Path
    from app.core.config import get_settings

    key = raw[idx:]
    candidate = Path(get_settings().evidence_local_path).resolve() / key
    try:
        return candidate.read_bytes().decode("utf-8", errors="replace")
    except Exception as exc:
        logger.warning("Could not read HTML snapshot %s (relocated: %s): %s", storage_path, candidate, exc)
        return None


@router.post("/{issue_id}/patches", response_model=PatchProposalOut, status_code=status.HTTP_201_CREATED)
async def propose_patch(
    issue_id: uuid.UUID,
    schema: PatchProposalCreate,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    """Propose a code patch for an issue using template defaults or AI generator."""
    stmt = select(Issue).join(Scan).join(Website).join(Project).where(
        Issue.id == issue_id,
        Project.organization_id == org_id
    )
    issue = (await db.execute(stmt)).scalar_one_or_none()
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found or access denied."
        )

    from app.patches.generator import generate_patch
    from app.core.enums import TechStack
    
    scan_stmt = select(Scan).where(Scan.id == issue.scan_id)
    scan = (await db.execute(scan_stmt)).scalar_one()
    tech_stack = getattr(scan, "tech_stack", TechStack.UNKNOWN)
    if not isinstance(tech_stack, TechStack):
        try:
            tech_stack = TechStack(str(tech_stack))
        except ValueError:
            tech_stack = TechStack.UNKNOWN

    # Feed the crawled page's real HTML into the AI patch agent so it can diff
    # against actual source instead of hitting the "no source file" branch and
    # emitting NO_PATCH. Templates don't need it; harmless when None.
    file_path, file_content = await _load_page_source_for_issue(db, issue)

    patch_res = await generate_patch(
        db,
        org_id,
        issue,
        tech_stack=tech_stack,
        allow_ai=schema.allow_ai,
        file_path=file_path,
        file_content=file_content,
    )
    if not patch_res:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not generate a patch for this issue category."
        )

    proposal = PatchProposal(
        id=uuid.uuid4(),
        issue_id=issue_id,
        tech_stack=patch_res.tech_stack,
        diff_content=patch_res.diff_content,
        status=PatchStatus.PROPOSED,
        generated_by=patch_res.generated_by,
        generator_rule_id=patch_res.generator_rule_id,
        notes=patch_res.notes
    )
    db.add(proposal)
    await db.commit()
    await db.refresh(proposal)
    return proposal


@router.get("/{issue_id}/patches", response_model=List[PatchProposalOut])
async def list_issue_patches(
    issue_id: uuid.UUID,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    """Retrieve all proposed patches for a given issue."""
    stmt = select(Issue).join(Scan).join(Website).join(Project).where(
        Issue.id == issue_id,
        Project.organization_id == org_id
    )
    issue = (await db.execute(stmt)).scalar_one_or_none()
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found or access denied."
        )

    result = await db.execute(
        select(PatchProposal)
        .where(PatchProposal.issue_id == issue_id)
        .order_by(PatchProposal.created_at.desc())
    )
    return list(result.scalars())


@router.post("/{issue_id}/patches/{patch_id}/apply", response_model=PatchProposalOut)
async def apply_issue_patch(
    issue_id: uuid.UUID,
    patch_id: uuid.UUID,
    schema: ApplyPatchRequest,
    org_id: uuid.UUID = Depends(get_current_org_id),
    db: AsyncSession = Depends(get_db)
):
    """Apply a proposed patch by pushing it to a new branch and creating a Pull Request."""
    stmt = select(PatchProposal).join(Issue).join(Scan).join(Website).join(Project).where(
        PatchProposal.id == patch_id,
        PatchProposal.issue_id == issue_id,
        Project.organization_id == org_id
    )
    patch_proposal = (await db.execute(stmt)).scalar_one_or_none()
    if not patch_proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patch proposal not found or access denied."
        )

    # Retrieve the website to get vcs_repo config
    website_stmt = select(Website).join(Scan).join(Issue).where(
        Issue.id == issue_id,
        Scan.id == Issue.scan_id,
        Website.id == Scan.website_id
    )
    website = (await db.execute(website_stmt)).scalar_one()

    branch_name = schema.branch_name
    if not branch_name:
        import time
        branch_name = f"seo-fix/{issue_id}_{int(time.time())}"

    github = GitHubIntegration()
    gitlab = GitLabIntegration()

    success = False
    vcs_response = None

    if github.is_configured():
        vcs_response = await github.create_pull_request(
            repo=website.vcs_repo,
            branch_name=branch_name,
            file_path=schema.file_path,
            file_content=schema.file_content,
            commit_message=schema.commit_message,
            pr_title=schema.title,
            pr_body=schema.body,
            default_branch=schema.default_branch
        )
        if vcs_response:
            success = True
    elif gitlab.is_configured():
        vcs_response = await gitlab.create_merge_request(
            project=website.vcs_repo,
            branch_name=branch_name,
            file_path=schema.file_path,
            file_content=schema.file_content,
            commit_message=schema.commit_message,
            mr_title=schema.title,
            mr_body=schema.body,
            default_branch=schema.default_branch
        )
        if vcs_response:
            success = True
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No VCS Integration configured. Configure GitHub or GitLab in settings first."
        )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="VCS API call failed. Verify repository path and token permissions."
        )

    patch_proposal.status = PatchStatus.APPLIED_EXTERNALLY
    patch_proposal.notes = (patch_proposal.notes or "") + f"\n[VCS PR created at {datetime.now(timezone.utc).isoformat()}]"
    await db.commit()
    await db.refresh(patch_proposal)
    return patch_proposal
