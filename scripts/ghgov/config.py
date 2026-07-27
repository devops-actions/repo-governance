"""Load repo-governance configuration from config/repo-governance.yml."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict

import yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "repo-governance.yml"


@dataclass
class NamingConvention:
    pattern: str
    prefix_length: int
    max_length: int

    def compiled(self) -> re.Pattern:
        return re.compile(self.pattern)


@dataclass
class GovernanceConfig:
    org: str
    naming_convention: NamingConvention
    labels: Dict[str, str]
    default_collaborator_permission: str = "push"
    default_repo_visibility: str = "private"
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    def label(self, key: str) -> str:
        try:
            return self.labels[key]
        except KeyError as exc:
            raise KeyError(f"Label '{key}' not defined in repo-governance config") from exc


def load_config(path: str | Path | None = None) -> GovernanceConfig:
    """Load and parse the governance config file.

    The org can be overridden with the GOVERNANCE_ORG environment variable,
    keeping the org configurable per-environment without editing the file.
    """
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    with open(config_path, "r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}

    org = os.environ.get("GOVERNANCE_ORG") or raw.get("org")
    if not org:
        raise ValueError("No 'org' configured (set config org: or GOVERNANCE_ORG env var)")

    nc_raw = raw.get("naming_convention", {})
    naming_convention = NamingConvention(
        pattern=nc_raw["pattern"],
        prefix_length=int(nc_raw["prefix_length"]),
        max_length=int(nc_raw["max_length"]),
    )

    return GovernanceConfig(
        org=org,
        naming_convention=naming_convention,
        labels=raw.get("labels", {}),
        default_collaborator_permission=raw.get("default_collaborator_permission", "push"),
        default_repo_visibility=raw.get("default_repo_visibility", "private"),
        raw=raw,
    )
