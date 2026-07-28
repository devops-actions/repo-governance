# repo-governance
Examples for handling IssueOps style governance.

## Repository lifecycle via issue-ops

This repo implements an issue-ops flow for requesting new repositories or
archiving existing ones, entirely through GitHub Issue Forms:

1. **Request** — open an issue using the
   [`🆕 Repository creation request`](.github/ISSUE_TEMPLATE/repo-create-request.yml)
   or [`🗄️ Repository archive request`](.github/ISSUE_TEMPLATE/repo-archive-request.yml)
   template. Each auto-applies a `repo-request:create` / `repo-request:archive` label.
2. **Check** (`.github/workflows/repo-request-check.yml`) — runs on
   `issues: opened/edited`. For create requests it validates the repo name
   against the naming convention in [`config/repo-governance.yml`](config/repo-governance.yml)
   and checks the name isn't already taken; for archive requests it checks the
   repo exists. Results are commented back on the issue. If everything is
   green, the issue is labeled `execute`; otherwise it's labeled
   `needs-changes` or `blocked` with details.
3. **Execute** (`.github/workflows/repo-request-execute.yml`) — runs when the
   `execute` label is applied. Creates or archives the repo. On create, it
   also grants the requester access and adds a README linking back to the
   issue and the workflow run that created it, then reports the outcome on
   the issue and closes it.

All GitHub API calls run as a GitHub App (`vars.APPLICATION_ID` +
`secrets.APPLICATION_PRIVATE_KEY`), never a personal token. The target
organization is set via the **`GOVERNANCE_ORG` repository variable**
(`vars.GOVERNANCE_ORG`, wired into all three workflows), which lets you point
this repo at a different org (e.g. a demo org) without editing tracked files.
It falls back to `org:` in `config/repo-governance.yml` if the variable is unset.

### Code layout

- `config/repo-governance.yml` — org, naming convention regex, label names.
- `scripts/ghgov/` — a small task DSL wrapping the recurring GitHub
  operations (`GovOpsClient`: list/get/create/archive repos, manage
  collaborators, comment/label issues, write files), plus GitHub App auth,
  config loading, issue-form parsing, and naming validation.
- `scripts/check_repo_request.py` / `scripts/execute_repo_request.py` — the
  entry points invoked by the two workflows above.
- `scripts/ensure_labels.py` (`.github/workflows/ensure-labels.yml`) —
  idempotently creates the labels used above; run manually or on changes to
  `config/repo-governance.yml`.
- `tests/` — unit tests for issue-form parsing and naming validation.

Run tests locally with `pip install -r scripts/requirements.txt pytest && pytest`.
