"""Version-control integrations for Auto-Fix Mode's "Developer Tasks" output.

STRICTLY OPT-IN and non-destructive: these create Issues or DRAFT pull/merge
requests for human review. They NEVER merge, push to protected branches, or
apply patches automatically. All are optional and gated on a token.
"""

from __future__ import annotations

import logging

from app.core.http_client import get_http_client
from app.integrations.base import Integration, register_integration

logger = logging.getLogger(__name__)


@register_integration
class GitHubIntegration(Integration):
    key = "github"
    name = "GitHub"
    category = "vcs"

    def is_configured(self) -> bool:
        return bool(self.settings.github_token)

    async def create_issue(
        self, repo: str | None, title: str, body: str, labels: list[str] | None = None
    ) -> dict | None:
        """Create a GitHub issue (a developer task). Returns the created issue
        JSON, or None if not configured / on failure. Never modifies code."""
        if not self.is_configured():
            return None
        repo = repo or self.settings.github_default_repo
        if not repo:
            logger.warning("GitHub issue creation skipped: no repo specified")
            return None
        headers = {
            "Authorization": f"Bearer {self.settings.github_token}",
            "Accept": "application/vnd.github+json",
        }
        payload = {"title": title, "body": body, "labels": labels or ["seo-audit"]}
        try:
            client = get_http_client()
            resp = await client.post(
                f"https://api.github.com/repos/{repo}/issues", headers=headers, json=payload, timeout=30.0
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:
            logger.warning("GitHub issue creation failed: %s", exc)
            return None

    async def create_pull_request(
        self,
        repo: str | None,
        branch_name: str,
        file_path: str,
        file_content: str,
        commit_message: str,
        pr_title: str,
        pr_body: str,
        default_branch: str = "main",
    ) -> dict | None:
        """Create a new branch, commit file contents, and open a Draft Pull Request.
        Returns the created PR JSON, or None if not configured / on failure."""
        if not self.is_configured():
            return None
        repo = repo or self.settings.github_default_repo
        if not repo:
            logger.warning("GitHub PR creation skipped: no repo specified")
            return None

        headers = {
            "Authorization": f"Bearer {self.settings.github_token}",
            "Accept": "application/vnd.github+json",
        }
        client = get_http_client()

        # 1. Get default branch latest commit SHA
        try:
            resp = await client.get(
                f"https://api.github.com/repos/{repo}/branches/{default_branch}",
                headers=headers,
                timeout=15.0
            )
            resp.raise_for_status()
            base_sha = resp.json()["commit"]["sha"]
        except Exception as exc:
            logger.warning("Failed to get default branch SHA for %s: %s", repo, exc)
            return None

        # 2. Create the new branch pointing to base_sha
        try:
            resp = await client.post(
                f"https://api.github.com/repos/{repo}/git/refs",
                headers=headers,
                json={"ref": f"refs/heads/{branch_name}", "sha": base_sha},
                timeout=15.0
            )
            resp.raise_for_status()
        except Exception as exc:
            logger.warning("Failed to create ref for branch %s in %s: %s", branch_name, repo, exc)
            return None

        # 3. Check if file exists to retrieve its current SHA
        file_sha = None
        try:
            resp = await client.get(
                f"https://api.github.com/repos/{repo}/contents/{file_path}",
                headers=headers,
                params={"ref": branch_name},
                timeout=15.0
            )
            if resp.status_code == 200:
                file_sha = resp.json().get("sha")
        except Exception:
            pass

        # 4. Commit file contents
        import base64
        encoded_content = base64.b64encode(file_content.encode("utf-8")).decode("utf-8")
        commit_payload = {
            "message": commit_message,
            "content": encoded_content,
            "branch": branch_name,
        }
        if file_sha:
            commit_payload["sha"] = file_sha

        try:
            resp = await client.put(
                f"https://api.github.com/repos/{repo}/contents/{file_path}",
                headers=headers,
                json=commit_payload,
                timeout=15.0
            )
            resp.raise_for_status()
        except Exception as exc:
            logger.warning("Failed to commit file %s in %s: %s", file_path, repo, exc)
            return None

        # 5. Create Draft Pull Request
        try:
            pr_payload = {
                "title": pr_title,
                "head": branch_name,
                "base": default_branch,
                "body": pr_body,
                "draft": True
            }
            resp = await client.post(
                f"https://api.github.com/repos/{repo}/pulls",
                headers=headers,
                json=pr_payload,
                timeout=15.0
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:
            logger.warning("Failed to create pull request in %s: %s", repo, exc)
            return None


@register_integration
class GitLabIntegration(Integration):
    key = "gitlab"
    name = "GitLab"
    category = "vcs"

    def is_configured(self) -> bool:
        return bool(self.settings.gitlab_token)

    async def create_issue(
        self, project: str | None, title: str, description: str, labels: list[str] | None = None
    ) -> dict | None:
        if not self.is_configured():
            return None
        project = project or self.settings.gitlab_default_project
        if not project:
            return None
        headers = {"PRIVATE-TOKEN": self.settings.gitlab_token}
        # project id/path must be URL-encoded when it's a path (group/repo -> group%2Frepo)
        encoded = project.replace("/", "%2F")
        payload = {"title": title, "description": description, "labels": ",".join(labels or ["seo-audit"])}
        try:
            client = get_http_client()
            resp = await client.post(
                f"https://gitlab.com/api/v4/projects/{encoded}/issues", headers=headers, json=payload, timeout=30.0
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:
            logger.warning("GitLab issue creation failed: %s", exc)
            return None

    async def create_merge_request(
        self,
        project: str | None,
        branch_name: str,
        file_path: str,
        file_content: str,
        commit_message: str,
        mr_title: str,
        mr_body: str,
        default_branch: str = "main",
    ) -> dict | None:
        """Create branch, commit files, and open a GitLab Merge Request prefixed with 'Draft:'.
        Returns the created MR JSON, or None if not configured / on failure."""
        if not self.is_configured():
            return None
        project = project or self.settings.gitlab_default_project
        if not project:
            return None

        import urllib.parse
        encoded_project = urllib.parse.quote_plus(project)
        headers = {"PRIVATE-TOKEN": self.settings.gitlab_token}
        client = get_http_client()

        # 1. Check if file exists in the main branch
        encoded_file_path = urllib.parse.quote_plus(file_path)
        action = "create"
        try:
            resp = await client.head(
                f"https://gitlab.com/api/v4/projects/{encoded_project}/repository/files/{encoded_file_path}",
                headers=headers,
                params={"ref": default_branch},
                timeout=15.0
            )
            if resp.status_code == 200:
                action = "update"
        except Exception:
            pass

        # 2. Create branch + commit changes via GitLab Commits API
        commit_payload = {
            "branch": branch_name,
            "start_branch": default_branch,
            "commit_message": commit_message,
            "actions": [
                {
                    "action": action,
                    "file_path": file_path,
                    "content": file_content
                }
            ]
        }

        try:
            resp = await client.post(
                f"https://gitlab.com/api/v4/projects/{encoded_project}/repository/commits",
                headers=headers,
                json=commit_payload,
                timeout=20.0
            )
            resp.raise_for_status()
        except Exception as exc:
            logger.warning("Failed to create branch/commit in GitLab project %s: %s", project, exc)
            return None

        # 3. Create Draft Merge Request
        mr_payload = {
            "source_branch": branch_name,
            "target_branch": default_branch,
            "title": f"Draft: {mr_title}",
            "description": mr_body,
        }

        try:
            resp = await client.post(
                f"https://gitlab.com/api/v4/projects/{encoded_project}/merge_requests",
                headers=headers,
                json=mr_payload,
                timeout=15.0
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:
            logger.warning("Failed to create GitLab merge request in project %s: %s", project, exc)
            return None

