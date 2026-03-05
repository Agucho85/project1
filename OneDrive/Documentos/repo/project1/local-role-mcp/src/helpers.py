"""Small pure-function utilities for local-role-mcp.

No dependency on MCP or config; only depends on policy.
"""

from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path

from policy import PathPolicy

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
PROMPT_EXTENSIONS: set[str] = {".md", ".yaml", ".yml", ".json", ".txt"}


# ---------------------------------------------------------------------------
# Filesystem
# ---------------------------------------------------------------------------
def contains_secrets_path(path: Path) -> bool:
    """Return True when any component of *path* contains the blocked term."""
    return PathPolicy.BLOCKED_TERM in str(path).lower()


def compute_sha256(path: Path) -> str:
    """SHA-256 hex digest of a file — rejects blocked paths."""
    PathPolicy.assert_allowed_path(path, "file_path")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def append_line(path: Path, line: str) -> None:
    """Append a single line to a file (uses append mode)."""
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")


# ---------------------------------------------------------------------------
# Text / slug
# ---------------------------------------------------------------------------
def slugify_action_name(action_name: str) -> str:
    """Normalise an action/feature name into a safe directory slug."""
    value = action_name.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    value = value.strip("_")
    return value or "mcp_sync"


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------
def build_plan_template(
    repo_name: str, action_slug: str, catalog_version: str
) -> str:
    """Return Markdown content for a new Plan.md file."""
    title = f"Plan_{action_slug}"
    lines = [
        f"# {title}",
        "",
        f"Repository: {repo_name}",
        f"Catalog version: {catalog_version}",
        f"Generated at: {datetime.now().isoformat(timespec='seconds')}",
        "",
        "## Objective",
        "Define the intended change with minimal required scope.",
        "",
        "## Scope",
        "- In scope:",
        "- Out of scope:",
        "",
        "## Ordered Steps",
        "1.",
        "2.",
        "3.",
        "",
        "## Validation",
        "- Tests/evidence:",
        "- Rollback checkpoints:",
    ]
    return "\n".join(lines) + "\n"


def build_steps_header(repo_name: str, action_slug: str) -> str:
    """Return Markdown header content for a new Steps_taken.md file."""
    title = f"Steps Taken - Plan_{action_slug}"
    return f"# {title}\n\nRepository: {repo_name}\n\n## Entries\n"
