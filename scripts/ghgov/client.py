"""GovOpsClient: a tiny task DSL over the GitHub REST API.

Each method is a self-contained recurring "task" used by the repo-governance
workflows (list repos, get a repo, check access, create/archive a repo,
manage collaborators, comment/label issues, write files). Keeping these as
small named tasks instead of ad-hoc requests calls scattered across scripts
makes the check/execute scripts read like a checklist.
"""
from __future__ import annotations

import base64
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import requests

from .auth import GITHUB_API_URL, get_installation_token_for_org


@dataclass
class GovOpsClient:
    org: str
    token: str
    api_url: str = GITHUB_API_URL

    @classmethod
    def from_app(cls, org: str) -> "GovOpsClient":
        """Build a client authenticated as the GitHub App installed on `org`."""
        token = get_installation_token_for_org(org)
        return cls(org=org, token=token)

    # -- low level ---------------------------------------------------
    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        url = path if path.startswith("http") else f"{self.api_url}{path}"
        resp = requests.request(method, url, headers=self._headers(), timeout=30, **kwargs)
        return resp

    # -- repo tasks ----------------------------------------------------
    def list_repos(self) -> List[str]:
        """Task: list all repo names in the org."""
        names: List[str] = []
        page = 1
        while True:
            resp = self._request(
                "GET", f"/orgs/{self.org}/repos", params={"per_page": 100, "page": page, "type": "all"}
            )
            resp.raise_for_status()
            batch = resp.json()
            if not batch:
                break
            names.extend(repo["name"] for repo in batch)
            page += 1
        return names

    def get_repo(self, name: str) -> Optional[Dict[str, Any]]:
        """Task: get a single repo's details, or None if it doesn't exist."""
        resp = self._request("GET", f"/repos/{self.org}/{name}")
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()

    def repo_exists(self, name: str) -> bool:
        """Task: check whether a repo already exists in the org."""
        return self.get_repo(name) is not None

    def create_repo(
        self, name: str, description: str = "", visibility: str = "private"
    ) -> Dict[str, Any]:
        """Task: create a new repo in the org."""
        resp = self._request(
            "POST",
            f"/orgs/{self.org}/repos",
            json={
                "name": name,
                "description": description or "",
                "private": visibility != "public",
                "auto_init": True,
            },
        )
        resp.raise_for_status()
        return resp.json()

    def archive_repo(self, name: str) -> Dict[str, Any]:
        """Task: archive an existing repo (read-only, reversible)."""
        resp = self._request("PATCH", f"/repos/{self.org}/{name}", json={"archived": True})
        resp.raise_for_status()
        return resp.json()

    # -- access tasks ----------------------------------------------------
    def get_repo_collaborators(self, name: str) -> List[Dict[str, Any]]:
        """Task: list direct collaborators (users) on a repo."""
        resp = self._request("GET", f"/repos/{self.org}/{name}/collaborators", params={"per_page": 100})
        resp.raise_for_status()
        return resp.json()

    def get_repo_teams(self, name: str) -> List[Dict[str, Any]]:
        """Task: list teams with access to a repo."""
        resp = self._request("GET", f"/repos/{self.org}/{name}/teams", params={"per_page": 100})
        resp.raise_for_status()
        return resp.json()

    def add_collaborator(self, name: str, username: str, permission: str = "push") -> None:
        """Task: grant a user access to a repo."""
        resp = self._request(
            "PUT",
            f"/repos/{self.org}/{name}/collaborators/{username}",
            json={"permission": permission},
        )
        resp.raise_for_status()

    # -- content tasks ---------------------------------------------------
    def create_or_update_file(
        self, name: str, path: str, content: str, message: str, branch: Optional[str] = None
    ) -> Dict[str, Any]:
        """Task: create or update a file (e.g. README.md) in a repo."""
        existing = self._request("GET", f"/repos/{self.org}/{name}/contents/{path}")
        sha = existing.json().get("sha") if existing.status_code == 200 else None

        payload: Dict[str, Any] = {
            "message": message,
            "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
        }
        if sha:
            payload["sha"] = sha
        if branch:
            payload["branch"] = branch

        resp = self._request("PUT", f"/repos/{self.org}/{name}/contents/{path}", json=payload)
        resp.raise_for_status()
        return resp.json()

    # -- issue tasks -------------------------------------------------------
    def comment_issue(self, repo: str, issue_number: int, body: str) -> Dict[str, Any]:
        """Task: post a comment on an issue."""
        resp = self._request(
            "POST", f"/repos/{self.org}/{repo}/issues/{issue_number}/comments", json={"body": body}
        )
        resp.raise_for_status()
        return resp.json()

    def ensure_label(self, repo: str, name: str, color: str = "ededed", description: str = "") -> None:
        """Task: create a label if it doesn't already exist (idempotent)."""
        resp = self._request("GET", f"/repos/{self.org}/{repo}/labels/{name}")
        if resp.status_code == 200:
            return
        resp = self._request(
            "POST",
            f"/repos/{self.org}/{repo}/labels",
            json={"name": name, "color": color, "description": description},
        )
        resp.raise_for_status()

    def add_labels(self, repo: str, issue_number: int, labels: List[str]) -> None:
        """Task: add one or more labels to an issue."""
        resp = self._request(
            "POST", f"/repos/{self.org}/{repo}/issues/{issue_number}/labels", json={"labels": labels}
        )
        resp.raise_for_status()

    def remove_label(self, repo: str, issue_number: int, label: str) -> None:
        """Task: remove a single label from an issue (ignores if not present)."""
        resp = self._request("DELETE", f"/repos/{self.org}/{repo}/issues/{issue_number}/labels/{label}")
        if resp.status_code not in (200, 404):
            resp.raise_for_status()

    def get_issue(self, repo: str, issue_number: int) -> Dict[str, Any]:
        """Task: get the full issue payload (title, body, labels, author, ...)."""
        resp = self._request("GET", f"/repos/{self.org}/{repo}/issues/{issue_number}")
        resp.raise_for_status()
        return resp.json()

    def get_issue_labels(self, repo: str, issue_number: int) -> List[str]:
        """Task: get the current label names on an issue."""
        return [label["name"] for label in self.get_issue(repo, issue_number).get("labels", [])]

    def close_issue(self, repo: str, issue_number: int) -> None:
        """Task: close an issue."""
        resp = self._request(
            "PATCH", f"/repos/{self.org}/{repo}/issues/{issue_number}", json={"state": "closed"}
        )
        resp.raise_for_status()
