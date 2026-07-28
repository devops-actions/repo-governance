import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from ghgov.issue_parser import parse_issue_form  # noqa: E402


def test_parses_simple_fields():
    body = (
        "### Repository name\n\n"
        "team1-my-service\n\n"
        "### Description\n\n"
        "A service for doing things.\n"
    )
    result = parse_issue_form(body)
    assert result["repository-name"] == "team1-my-service"
    assert result["description"] == "A service for doing things."


def test_no_response_becomes_none():
    body = "### Reason for archiving\n\n_No response_\n"
    result = parse_issue_form(body)
    assert result["reason-for-archiving"] is None


def test_empty_body_returns_empty_dict():
    assert parse_issue_form("") == {}


def test_multiline_values_are_preserved():
    body = "### Description\n\nLine one.\nLine two.\n\n### Repository name\n\nteam1-x\n"
    result = parse_issue_form(body)
    assert result["description"] == "Line one.\nLine two."
    assert result["repository-name"] == "team1-x"
