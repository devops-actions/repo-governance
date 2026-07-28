import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from ghgov.config import GovernanceConfig, NamingConvention  # noqa: E402
from ghgov.validation import validate_repo_name  # noqa: E402


def _config() -> GovernanceConfig:
    return GovernanceConfig(
        org="my-org",
        naming_convention=NamingConvention(
            pattern=r"^[a-z0-9]{5}-[a-z0-9-]+$", prefix_length=5, max_length=50
        ),
        labels={},
    )


def test_valid_name_passes():
    result = validate_repo_name("team1-my-service", _config())
    assert result.valid
    assert not result.errors


def test_missing_name_fails():
    result = validate_repo_name("", _config())
    assert not result.valid
    assert result.errors


def test_wrong_prefix_length_fails():
    result = validate_repo_name("team-my-service", _config())
    assert not result.valid
    assert any("Prefix" in e for e in result.errors)


def test_pattern_mismatch_fails():
    result = validate_repo_name("Team1_My_Service", _config())
    assert not result.valid


def test_too_long_fails():
    long_name = "team1-" + ("a" * 60)
    result = validate_repo_name(long_name, _config())
    assert not result.valid
    assert any("exceeds" in e for e in result.errors)
