"""Parse GitHub Issue Forms bodies into a plain dict.

GitHub renders an issue form submission as Markdown of the shape::

    ### Repository name

    my-repo-name

    ### Description

    Some description text

Each field becomes a `### <label>` heading followed by the submitted value
(or the literal `_No response_` for empty optional fields). This module turns
that Markdown back into `{"repository-name": "my-repo-name", ...}` using a
slugified version of the heading as the key.
"""
from __future__ import annotations

import re
from typing import Dict, Optional

_HEADING_RE = re.compile(r"^###\s+(.+?)\s*$", re.MULTILINE)


def _slugify(label: str) -> str:
    slug = label.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    return slug.strip("-")


def parse_issue_form(body: str) -> Dict[str, Optional[str]]:
    """Parse an issue form body into a dict keyed by slugified field label.

    Values of `_No response_` (optional fields left empty) are returned as
    None. Whitespace around values is stripped.
    """
    body = body or ""
    matches = list(_HEADING_RE.finditer(body))
    result: Dict[str, Optional[str]] = {}

    for idx, match in enumerate(matches):
        label = match.group(1)
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(body)
        value = body[start:end].strip()
        if value == "_No response_" or value == "":
            value = None
        result[_slugify(label)] = value

    return result
