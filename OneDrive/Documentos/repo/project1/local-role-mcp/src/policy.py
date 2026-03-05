"""Exceptions and path-security policy for local-role-mcp."""

from __future__ import annotations

from functools import wraps
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------
class ConfigValidationError(ValueError):
    """Raised when the role catalog YAML fails schema validation."""


class PathPolicyError(ValueError):
    """Raised when a path or text violates the blocked-term policy."""


# ---------------------------------------------------------------------------
# PathPolicy
# ---------------------------------------------------------------------------
class PathPolicy:
    """Central guard that rejects any path or text containing blocked terms."""

    BLOCKED_TERM = "secrets"

    @classmethod
    def assert_allowed_text(cls, value: str, field_name: str = "path") -> None:
        if cls.BLOCKED_TERM in value.lower():
            raise PathPolicyError(
                f"PathPolicy violation: '{field_name}' contains blocked term "
                f"'{cls.BLOCKED_TERM}'."
            )

    @classmethod
    def assert_allowed_path(cls, path: Path, field_name: str = "path") -> None:
        cls.assert_allowed_text(str(path), field_name=field_name)


# ---------------------------------------------------------------------------
# Decorator
# ---------------------------------------------------------------------------
_PATH_KWARG_TOKENS = ("path", "file", "dir", "directory", "repo")


def enforce_path_policy(func: Any) -> Any:
    """Defence-in-depth decorator that checks keyword arguments with
    path-related names (and Path positional args) against PathPolicy.

    Positional strings are NOT checked because they may carry free-text
    content (e.g. problem_statement) where the word 'secrets' is
    legitimate context.
    """

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        # Positional: only Path objects
        for idx, value in enumerate(args):
            if isinstance(value, Path):
                PathPolicy.assert_allowed_path(value, field_name=f"arg_{idx}")

        # Keyword: check args whose name contains a path-related token
        for key, value in kwargs.items():
            key_lower = key.lower()
            if not any(token in key_lower for token in _PATH_KWARG_TOKENS):
                continue
            if isinstance(value, Path):
                PathPolicy.assert_allowed_path(value, field_name=key)
            elif isinstance(value, str):
                PathPolicy.assert_allowed_text(value, field_name=key)
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    if isinstance(item, str):
                        PathPolicy.assert_allowed_text(
                            item, field_name=f"{key}[{i}]"
                        )

        return func(*args, **kwargs)

    return wrapper
