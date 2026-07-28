# repo-governance

## Purpose
Issue-ops style automation for requesting creation or archival of GitHub
repositories via Issue Forms, with automated naming-convention and
existence checks before execution.

## Layout
- `config/repo-governance.yml` — org, naming convention regex/lengths, label names.
- `.github/ISSUE_TEMPLATE/` — `repo-create-request.yml`, `repo-archive-request.yml`.
- `.github/workflows/` — `repo-request-check.yml` (validate), `repo-request-execute.yml` (act).
- `scripts/ghgov/` — task DSL: `client.py` (GovOpsClient), `auth.py` (GitHub App auth),
  `config.py`, `issue_parser.py`, `validation.py`.
- `scripts/check_repo_request.py`, `scripts/execute_repo_request.py` — workflow entry points.
- `tests/` — pytest unit tests (no network calls).

## Conventions
- All GitHub API access goes through `GovOpsClient`, authenticated as a GitHub
  App via `vars.APPLICATION_ID` / `secrets.APPLICATION_PRIVATE_KEY`. Never use
  a personal access token.
- Add new recurring GitHub operations as a new method on `GovOpsClient` rather
  than inline `requests` calls in the workflow scripts.
- Keep `scripts/check_repo_request.py` (validation/reporting only, no
  mutation of target repos) separate from `scripts/execute_repo_request.py`
  (the only place that creates/archives repos or grants access).
- Run `pip install -r scripts/requirements.txt pytest && pytest` before
  committing changes under `scripts/`.
