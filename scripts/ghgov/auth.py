"""GitHub App authentication helpers.

Generates a short-lived App JWT from vars.APPLICATION_ID / secrets
.APPLICATION_PRIVATE_KEY and exchanges it for an installation access token
scoped to the configured org, so all governance API calls run as the app
rather than a personal token.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass

import jwt
import requests

GITHUB_API_URL = os.environ.get("GITHUB_API_URL", "https://api.github.com")


@dataclass
class AppCredentials:
    app_id: str
    private_key: str

    @classmethod
    def from_env(cls) -> "AppCredentials":
        app_id = os.environ.get("APPLICATION_ID")
        private_key = os.environ.get("APPLICATION_PRIVATE_KEY")
        if not app_id or not private_key:
            raise ValueError(
                "APPLICATION_ID and APPLICATION_PRIVATE_KEY must be set "
                "(from vars.APPLICATION_ID / secrets.APPLICATION_PRIVATE_KEY)"
            )
        return cls(app_id=app_id, private_key=private_key)


def build_app_jwt(creds: AppCredentials) -> str:
    """Build a short-lived (10 minute) JWT identifying the GitHub App."""
    now = int(time.time())
    payload = {
        "iat": now - 60,  # allow for clock drift
        "exp": now + (10 * 60),
        "iss": creds.app_id,
    }
    return jwt.encode(payload, creds.private_key, algorithm="RS256")


def get_installation_id(app_jwt: str, org: str) -> int:
    """Look up the installation id of the app for the given org."""
    resp = requests.get(
        f"{GITHUB_API_URL}/orgs/{org}/installation",
        headers={
            "Authorization": f"Bearer {app_jwt}",
            "Accept": "application/vnd.github+json",
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["id"]


def get_installation_token(app_jwt: str, installation_id: int) -> str:
    """Exchange the app JWT for an installation access token."""
    resp = requests.post(
        f"{GITHUB_API_URL}/app/installations/{installation_id}/access_tokens",
        headers={
            "Authorization": f"Bearer {app_jwt}",
            "Accept": "application/vnd.github+json",
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["token"]


def get_installation_token_for_org(org: str, creds: AppCredentials | None = None) -> str:
    """Full flow: build app JWT -> resolve installation -> get access token."""
    creds = creds or AppCredentials.from_env()
    app_jwt = build_app_jwt(creds)
    installation_id = get_installation_id(app_jwt, org)
    return get_installation_token(app_jwt, installation_id)
