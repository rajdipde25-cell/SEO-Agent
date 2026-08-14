from __future__ import annotations

import uuid
import pytest
import httpx
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import status

from app.main import app
from app.core.db import get_db
from app.api.deps import get_current_user, get_current_org_id
from app.models.identity import User
from app.models.hierarchy import Website, Project
from app.models.scan import Scan
from app.models.issue import Issue
from app.models.prompt_patch import PatchProposal
from app.core.enums import IssueStatus, Severity, PatchGeneratedBy, PatchStatus, TechStack
from app.integrations.vcs import GitHubIntegration, GitLabIntegration
from app.patches.generator import PatchResult

@pytest.mark.asyncio
async def test_github_create_pull_request():
    settings = MagicMock(
        github_token="gh-token",
        github_default_repo="owner/repo"
    )
    integration = GitHubIntegration(settings=settings)
    assert integration.is_configured() is True

    mock_resp_branch = MagicMock()
    mock_resp_branch.raise_for_status = MagicMock()
    mock_resp_branch.json = MagicMock(return_value={"commit": {"sha": "base-sha-123"}})

    mock_resp_ref = MagicMock()
    mock_resp_ref.raise_for_status = MagicMock()

    mock_resp_contents_get = MagicMock()
    mock_resp_contents_get.status_code = 200
    mock_resp_contents_get.json = MagicMock(return_value={"sha": "file-sha-456"})

    mock_resp_contents_put = MagicMock()
    mock_resp_contents_put.raise_for_status = MagicMock()

    mock_resp_pulls = MagicMock()
    mock_resp_pulls.raise_for_status = MagicMock()
    mock_resp_pulls.json = MagicMock(return_value={"html_url": "https://github.com/owner/repo/pull/1"})

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(side_effect=[mock_resp_branch, mock_resp_contents_get])
    mock_client.post = AsyncMock(side_effect=[mock_resp_ref, mock_resp_pulls])
    mock_client.put = AsyncMock(return_value=mock_resp_contents_put)

    with patch("app.integrations.vcs.get_http_client", return_value=mock_client):
        res = await integration.create_pull_request(
            repo=None,
            branch_name="seo-fix-branch",
            file_path="templates/head.html",
            file_content="<head><title>Fixed</title></head>",
            commit_message="Fix missing viewport",
            pr_title="Fix SEO viewport issue",
            pr_body="Adds viewport meta tag for mobile compliance."
        )

    assert res is not None
    assert res["html_url"] == "https://github.com/owner/repo/pull/1"


@pytest.mark.asyncio
async def test_gitlab_create_merge_request():
    settings = MagicMock(
        gitlab_token="gl-token",
        gitlab_default_project="group/project"
    )
    integration = GitLabIntegration(settings=settings)
    assert integration.is_configured() is True

    mock_resp_head = MagicMock()
    mock_resp_head.status_code = 200

    mock_resp_commit = MagicMock()
    mock_resp_commit.raise_for_status = MagicMock()

    mock_resp_mr = MagicMock()
    mock_resp_mr.raise_for_status = MagicMock()
    mock_resp_mr.json = MagicMock(return_value={"web_url": "https://gitlab.com/group/project/-/merge_requests/1"})

    mock_client = MagicMock()
    mock_client.head = AsyncMock(return_value=mock_resp_head)
    mock_client.post = AsyncMock(side_effect=[mock_resp_commit, mock_resp_mr])

    with patch("app.integrations.vcs.get_http_client", return_value=mock_client):
        res = await integration.create_merge_request(
            project=None,
            branch_name="seo-fix-branch",
            file_path="templates/head.html",
            file_content="<head><title>Fixed</title></head>",
            commit_message="Fix missing viewport",
            mr_title="Fix SEO viewport issue",
            mr_body="Adds viewport meta tag for mobile compliance."
        )

    assert res is not None
    assert res["web_url"] == "https://gitlab.com/group/project/-/merge_requests/1"


@pytest.mark.asyncio
async def test_api_propose_and_apply_patch(db_session):
    from app.models.identity import Organization, OrgMembership
    from app.core.enums import OrgRole

    # Setup database records
    org_id = uuid.uuid4()
    user_id = uuid.uuid4()
    
    test_user = User(id=user_id, email="dev@example.com", hashed_password="hashed_password", full_name="Dev")
    db_session.add(test_user)
    
    org = Organization(id=org_id, name="Dev Org")
    db_session.add(org)
    
    membership = OrgMembership(id=uuid.uuid4(), user_id=user_id, organization_id=org_id, role=OrgRole.ADMIN)
    db_session.add(membership)
    
    project = Project(id=uuid.uuid4(), name="SEO Project", organization_id=org_id)
    db_session.add(project)
    
    website = Website(id=uuid.uuid4(), project_id=project.id, name="Test Website", root_url="https://example.com")
    db_session.add(website)
    
    scan = Scan(id=uuid.uuid4(), website_id=website.id, status="completed")
    db_session.add(scan)
    
    issue = Issue(
        id=uuid.uuid4(),
        scan_id=scan.id,
        rule_id="onpage.missing_meta_description",
        category="onpage",
        plugin_id="onpage_seo",
        title="Missing meta description",
        description="The home page is missing a meta description tag.",
        severity=Severity.HIGH,
        confidence_score=1.0,
        business_impact="Low click-through rates from search results.",
        seo_impact="Meta descriptions help describe page content to searchers.",
        implementation_guidance="Add meta description in head.",
        affected_urls=["https://example.com/"],
        evidence=[{"description": "Missing tag", "source_url": "https://example.com/"}],
        status=IssueStatus.OPEN
    )
    db_session.add(issue)
    await db_session.commit()

    # Setup mocks & dependencies overrides
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_current_user] = lambda: test_user
    app.dependency_overrides[get_current_org_id] = lambda: org_id

    mock_patch_result = PatchResult(
        diff_content="--- a/head.html\n+++ b/head.html\n+<meta name=\"description\" content=\"Hello\">",
        generated_by=PatchGeneratedBy.TEMPLATE,
        generator_rule_id="onpage.missing_meta_description",
        tech_stack="unknown",
        notes="Template notes"
    )

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Propose Patch
        with patch("app.patches.generator.generate_patch", return_value=mock_patch_result):
            resp = await ac.post(f"/api/issues/{issue.id}/patches", json={"allow_ai": False})
            assert resp.status_code == status.HTTP_201_CREATED
            data = resp.json()
            assert data["diff_content"] == mock_patch_result.diff_content
            assert data["status"] == "proposed"
            patch_id = data["id"]

        # 2. List Patches
        resp_list = await ac.get(f"/api/issues/{issue.id}/patches")
        assert resp_list.status_code == status.HTTP_200_OK
        list_data = resp_list.json()
        assert len(list_data) == 1
        assert list_data[0]["id"] == patch_id

        # 3. Apply Patch (Simulating configured GitHub integration)
        apply_payload = {
            "file_path": "templates/head.html",
            "file_content": "<head><meta name=\"description\" content=\"Hello\"></head>",
            "commit_message": "Fix SEO issue",
            "title": "Fix missing description",
            "body": "PR description body"
        }
        
        with patch("app.integrations.vcs.GitHubIntegration.is_configured", return_value=True), \
             patch("app.integrations.vcs.GitHubIntegration.create_pull_request", return_value={"html_url": "https://github.com/pr"}):
            resp_apply = await ac.post(f"/api/issues/{issue.id}/patches/{patch_id}/apply", json=apply_payload)
            assert resp_apply.status_code == status.HTTP_200_OK
            apply_data = resp_apply.json()
            assert apply_data["status"] == "applied_externally"

    # Clean up overrides
    app.dependency_overrides.clear()
