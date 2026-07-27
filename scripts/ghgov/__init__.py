"""ghgov: a tiny task DSL for GitHub issue-ops repo governance.

This package wraps the handful of GitHub REST operations the repo-governance
workflows need (list/get/create/archive repos, manage collaborators, comment
and label issues, write files) behind small, recurring "task" functions on
GovOpsClient so the workflow scripts stay declarative and readable.
"""

from .client import GovOpsClient
from .config import GovernanceConfig, load_config
from .issue_parser import parse_issue_form
from .validation import ValidationResult, validate_repo_name

__all__ = [
    "GovOpsClient",
    "GovernanceConfig",
    "load_config",
    "parse_issue_form",
    "ValidationResult",
    "validate_repo_name",
]
