#!/usr/bin/env python3
"""Execute an approved repo-request issue (create or archive the repo).

Triggered when the "execute" label is applied to an issue (after
check_repo_request.py has validated it). Performs the actual GitHub
operation, grants the requester access (create only), writes a README
linking back to the workflow run (create only), and reports the result back
on the issue.

Required environment variables:
  GITHUB_REPOSITORY  owner/repo of the repository the issue lives in
  GITHUB_SERVER_URL, GITHUB_RUN_ID  used to build the workflow run link
  ISSUE_NUMBER       the issue number to execute
  APPLICATION_ID / APPLICATION_PRIVATE_KEY  GitHub App credentials
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from ghgov import GovOpsClient, load_config, parse_issue_form  # noqa: E402


def _governance_repo_full() -> str:
    return os.environ["GITHUB_REPOSITORY"]


def _governance_repo() -> str:
    return _governance_repo_full().split("/", 1)[1]


def _run_url() -> str:
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    return f"{server}/{_governance_repo_full()}/actions/runs/{run_id}"


def execute_create(client: GovOpsClient, gov_repo: str, issue: dict, fields: dict, config) -> None:
    issue_number = issue["number"]
    repo_name = (fields.get("repository-name") or "").strip()
    description = fields.get("description") or ""
    requester = issue["user"]["login"]
    run_url = _run_url()
    issue_url = issue["html_url"]

    client.create_repo(repo_name, description, visibility=config.default_repo_visibility)
    client.add_collaborator(repo_name, requester, config.default_collaborator_permission)

    readme = (
        f"# {repo_name}\n\n"
        f"{description}\n\n"
        "## About this repository\n\n"
        f"This repository was created via the repo-governance issue-ops workflow, "
        f"requested in [{gov_repo}#{issue_number}]({issue_url}) and created by "
        f"[this workflow run]({run_url}).\n"
    )
    client.create_or_update_file(repo_name, "README.md", readme, "Add README linking back to creation workflow")

    repo_url = f"https://github.com/{config.org}/{repo_name}"
    client.comment_issue(
        gov_repo,
        issue_number,
        (
            f"✅ Repository [{config.org}/{repo_name}]({repo_url}) has been created.\n\n"
            f"- Added `{requester}` with `{config.default_collaborator_permission}` access.\n"
            f"- Added a README linking back to this request.\n"
            f"- Workflow run: {run_url}"
        ),
    )
    client.remove_label(gov_repo, issue_number, config.label("execute"))
    client.add_labels(gov_repo, issue_number, [config.label("completed")])
    client.close_issue(gov_repo, issue_number)


def execute_archive(client: GovOpsClient, gov_repo: str, issue: dict, fields: dict, config) -> None:
    issue_number = issue["number"]
    repo_name = (fields.get("repository-name") or "").strip()
    run_url = _run_url()

    client.archive_repo(repo_name)

    client.comment_issue(
        gov_repo,
        issue_number,
        (
            f"✅ Repository `{config.org}/{repo_name}` has been archived.\n\n"
            f"- Workflow run: {run_url}"
        ),
    )
    client.remove_label(gov_repo, issue_number, config.label("execute"))
    client.add_labels(gov_repo, issue_number, [config.label("completed")])
    client.close_issue(gov_repo, issue_number)


def main() -> int:
    config = load_config()
    gov_repo = _governance_repo()
    issue_number = int(os.environ["ISSUE_NUMBER"])

    client = GovOpsClient.from_app(config.org)
    issue = client.get_issue(gov_repo, issue_number)
    labels = [label["name"] for label in issue.get("labels", [])]
    fields = parse_issue_form(issue.get("body") or "")

    is_create = config.label("create_request") in labels
    is_archive = config.label("archive_request") in labels

    try:
        if is_create:
            execute_create(client, gov_repo, issue, fields, config)
        elif is_archive:
            execute_archive(client, gov_repo, issue, fields, config)
        else:
            print(f"Issue #{issue_number} has no recognized repo-request label, skipping.")
            return 0
    except Exception as exc:  # noqa: BLE001 - report failure back on the issue
        client.comment_issue(gov_repo, issue_number, f"❌ Execution failed: {exc}")
        client.remove_label(gov_repo, issue_number, config.label("execute"))
        client.add_labels(gov_repo, issue_number, [config.label("failed")])
        raise

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
