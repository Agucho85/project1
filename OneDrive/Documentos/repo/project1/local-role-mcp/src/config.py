"""Role catalog loading and schema validation for local-role-mcp."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from policy import ConfigValidationError, PathPolicy

# ---------------------------------------------------------------------------
# Paths (resolved relative to project root)
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "roles.yaml"


# ---------------------------------------------------------------------------
# Validators
# ---------------------------------------------------------------------------
def _require_dict(config: Any) -> dict[str, Any]:
    if not isinstance(config, dict):
        raise ConfigValidationError(
            "Config root must be a YAML mapping/object."
        )
    return config


def _require_list_of_strings(
    config: dict[str, Any], field_name: str
) -> list[str]:
    value = config.get(field_name)
    if not isinstance(value, list) or any(
        not isinstance(item, str) for item in value
    ):
        raise ConfigValidationError(
            f"'{field_name}' must be a list of strings."
        )
    return value


def _validate_roles(roles: Any) -> dict[str, Any]:
    if not isinstance(roles, dict) or not roles:
        raise ConfigValidationError("'roles' must be a non-empty mapping.")

    validated_roles: dict[str, Any] = {}
    for role_id, data in roles.items():
        if not isinstance(role_id, str) or not role_id.strip():
            raise ConfigValidationError(
                "Each role key must be a non-empty string."
            )
        if not isinstance(data, dict):
            raise ConfigValidationError(
                f"Role '{role_id}' must be a mapping/object."
            )
        display_name = data.get("display_name")
        summary = data.get("summary")
        required_sections = data.get("required_sections")
        if not isinstance(display_name, str) or not display_name.strip():
            raise ConfigValidationError(
                f"Role '{role_id}' requires a non-empty string 'display_name'."
            )
        if not isinstance(summary, str) or not summary.strip():
            raise ConfigValidationError(
                f"Role '{role_id}' requires a non-empty string 'summary'."
            )
        if not isinstance(required_sections, list) or any(
            not isinstance(item, str) or not item.strip()
            for item in required_sections
        ):
            raise ConfigValidationError(
                f"Role '{role_id}' requires 'required_sections' as a list of "
                f"non-empty strings."
            )
        # DEF-3: preserve all original fields for extensibility
        validated = dict(data)
        validated["display_name"] = display_name
        validated["summary"] = summary
        validated["required_sections"] = required_sections
        validated_roles[role_id] = validated

    return validated_roles


def _validate_config(raw_config: Any) -> dict[str, Any]:
    config = _require_dict(raw_config)
    catalog_version = config.get("catalog_version")
    if not isinstance(catalog_version, str) or not catalog_version.strip():
        raise ConfigValidationError(
            "'catalog_version' must be a non-empty string."
        )

    ulpiano_maxims = _require_list_of_strings(config, "ulpiano_maxims")
    workflow = _require_list_of_strings(config, "workflow")
    roles = _validate_roles(config.get("roles"))

    return {
        "catalog_version": catalog_version,
        "ulpiano_maxims": ulpiano_maxims,
        "workflow": workflow,
        "roles": roles,
    }


# ---------------------------------------------------------------------------
# Public loaders
# ---------------------------------------------------------------------------
def load_config(config_path: Path | None = None) -> dict[str, Any]:
    """Load optimistically — raises on any error."""
    path = config_path or CONFIG_PATH
    try:
        PathPolicy.assert_allowed_path(path, "config_path")
        with path.open("r", encoding="utf-8") as file:
            raw = yaml.safe_load(file)
        return _validate_config(raw)
    except FileNotFoundError as error:
        raise ConfigValidationError(
            f"Config file not found: {path}"
        ) from error
    except yaml.YAMLError as error:
        raise ConfigValidationError(
            f"Invalid YAML in config file: {error}"
        ) from error


def safe_load_config(
    config_path: Path | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Load defensively — returns (config, None) or (None, error_message)."""
    from policy import PathPolicyError

    try:
        return load_config(config_path), None
    except (ConfigValidationError, PathPolicyError) as error:
        return None, str(error)
