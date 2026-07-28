#!/usr/bin/env python3
"""Check a repo-request issue: validate naming convention, then existence.

Triggered on `issues: opened/edited`. Determines whether the issue is a
create-request or archive-request from its labels, runs the relevant checks,
comments the results on the issue, and applies the "execute" label when every
check is green (so a separate workflow can perform the actual action).

Required environment variables:
  GITHUB_REPOSITORY  owner/repo of the repository the issue lives in
  ISSUE_NUMBER       the issue number to check
  APPLICATION_ID / APPLICATION_PRIVATE_KEY  GitHub App credentials
"""
from __future__ import annotations

import os
import sys
from typing import List

sys.path.insert(0, os.path.dirname(__file__))

from ghgov import GovOpsClient, load_config, parse_issue_form, validate_repo_name  # noqa: E402

CHECK_ORDER = ("create", "archive")


def _governance_repo() -> str:
    full = os.environ["GITHUB_REPOSITORY"]
    return full.split("/", 1)[1]


def _reset_state_labels(client: GovOpsClient, repo: str, issue_number: int, config) -> None:
    for key in ("execute", "needs_changes", "blocked", "completed", "failed"):
        label = config.labels.get(key)
        if label:
            client.remove_label(repo, issue_number, label)


def _request_type(labels: List[str], config) -> str | None:
    if config.label("create_request") in labels:
        return "create"
    if config.label("archive_request") in labels:
        return "archive"
    return None


def check_create(client: GovOpsClient, repo: str, issue_number: int, fields: dict, config) -> None:
    repo_name = (fields.get("repository-name") or "").strip()
    description = fields.get("description") or ""

    result = validate_repo_name(repo_name, config)
    lines = [f"### Repo creation checks for `{repo_name}`", ""]
    lines += [f"- ✅ {c}" for c in result.checks]
    lines += [f"- ❌ {e}" for e in result.errors]

    if not result.valid:
        lines.append("")
        lines.append("Please update the issue to fix the items above.")
        client.comment_issue(repo, issue_number, "\n".join(lines))
        client.add_labels(repo, issue_number, [config.label("needs_changes")])
        return

    if client.repo_exists(repo_name):
        lines.append("")
        lines.append(f"- ❌ Repository `{config.org}/{repo_name}` already exists.")
        client.comment_issue(repo, issue_number, "\n".join(lines))
        client.add_labels(repo, issue_number, [config.label("blocked")])
        return

    lines.append(f"- ✅ Repository `{config.org}/{repo_name}` does not exist yet.")
    lines.append("")
    lines.append("All checks passed ✅. Labeling for execution.")
    if description:
        lines.append(f"\nDescription to be used: \"{description}\"")
    client.comment_issue(repo, issue_number, "\n".join(lines))
    client.add_labels(repo, issue_number, [config.label("execute")])


def check_archive(client: GovOpsClient, repo: str, issue_number: int, fields: dict, config) -> None:
    repo_name = (fields.get("repository-name") or "").strip()
    lines = [f"### Repo archive checks for `{repo_name}`", ""]

    if not repo_name:
        lines.append("- ❌ Repository name is missing.")
        client.comment_issue(repo, issue_number, "\n".join(lines))
        client.add_labels(repo, issue_number, [config.label("needs_changes")])
        return

    if not client.repo_exists(repo_name):
        lines.append(f"- ❌ Repository `{config.org}/{repo_name}` does not exist.")
        client.comment_issue(repo, issue_number, "\n".join(lines))
        client.add_labels(repo, issue_number, [config.label("blocked")])
        return

    lines.append(f"- ✅ Repository `{config.org}/{repo_name}` exists and can be archived.")
    lines.append("")
    lines.append("All checks passed ✅. Labeling for execution.")
    client.comment_issue(repo, issue_number, "\n".join(lines))
    client.add_labels(repo, issue_number, [config.label("execute")])


def main() -> int:
    config = load_config()
    repo = _governance_repo()
    issue_number = int(os.environ["ISSUE_NUMBER"])

    client = GovOpsClient.from_app(config.org)

    issue = client.get_issue(repo, issue_number)
    labels = [label["name"] for label in issue.get("labels", [])]
    request_type = _request_type(labels, config)

    if request_type is None:
        print(f"Issue #{issue_number} has no recognized repo-request label, skipping.")
        return 0

    _reset_state_labels(client, repo, issue_number, config)
    fields = parse_issue_form(issue.get("body") or "")

    if request_type == "create":
        check_create(client, repo, issue_number, fields, config)
    else:
        check_archive(client, repo, issue_number, fields, config)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
