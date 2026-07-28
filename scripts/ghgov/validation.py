"""Repo name validation against the configured naming convention."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from .config import GovernanceConfig


@dataclass
class ValidationResult:
    valid: bool
    checks: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)


def validate_repo_name(name: str, config: GovernanceConfig) -> ValidationResult:
    """Validate a requested repo name against the naming convention.

    Checks (all must pass):
      1. Name is present.
      2. Overall length <= max_length.
      3. Name matches the configured pattern (prefix-name shape).
      4. The prefix segment (before the first "-") is exactly prefix_length.
    """
    nc = config.naming_convention
    checks: List[str] = []
    errors: List[str] = []

    if not name:
        return ValidationResult(valid=False, errors=["Repository name is missing."])

    if len(name) <= nc.max_length:
        checks.append(f"Length {len(name)} is within the max of {nc.max_length} characters.")
    else:
        errors.append(f"Length {len(name)} exceeds the max of {nc.max_length} characters.")

    if nc.compiled().match(name):
        checks.append(f"Name matches the naming convention pattern `{nc.pattern}`.")
    else:
        errors.append(f"Name does not match the naming convention pattern `{nc.pattern}`.")

    prefix = name.split("-", 1)[0]
    if len(prefix) == nc.prefix_length:
        checks.append(f"Prefix `{prefix}` is exactly {nc.prefix_length} characters.")
    else:
        errors.append(
            f"Prefix `{prefix}` is {len(prefix)} characters; must be exactly {nc.prefix_length}."
        )

    return ValidationResult(valid=not errors, checks=checks, errors=errors)
