#!/usr/bin/env python3
"""Ensure all repo-governance labels exist on the governance repo (idempotent).

Run manually (workflow_dispatch) or whenever config/repo-governance.yml
label names change.

Required environment variables:
  GITHUB_REPOSITORY  owner/repo of the repository the issues live in
  APPLICATION_ID / APPLICATION_PRIVATE_KEY  GitHub App credentials
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from ghgov import GovOpsClient, load_config  # noqa: E402

LABEL_STYLE = {
    "create_request": ("1d76db", "Request to create a new repository"),
    "archive_request": ("5319e7", "Request to archive an existing repository"),
    "execute": ("0e8a16", "Checks passed, ready for automated execution"),
    "needs_changes": ("d93f0b", "Request needs changes before it can proceed"),
    "blocked": ("b60205", "Request is blocked (e.g. name taken / repo missing)"),
    "completed": ("0e8a16", "Request has been executed successfully"),
    "failed": ("b60205", "Execution of the request failed"),
}


def main() -> int:
    config = load_config()
    repo = os.environ["GITHUB_REPOSITORY"].split("/", 1)[1]
    client = GovOpsClient.from_app(config.org)

    for key, (color, description) in LABEL_STYLE.items():
        label = config.labels.get(key)
        if not label:
            continue
        client.ensure_label(repo, label, color=color, description=description)
        print(f"Ensured label '{label}' exists.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
