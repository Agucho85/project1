"""local-role-mcp — MCP server for role-based workflow orchestration.

This module only defines MCP tool endpoints.  All business logic lives in:
  policy.py   — PathPolicy, exceptions, decorator
  config.py   — Catalog loading & schema validation
  helpers.py  — Filesystem, slug, template utilities
  sync.py     — Multi-repo synchronization helpers
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

import config as config_mod
import helpers as helpers_mod
import sync as sync_mod
from policy import PathPolicy, PathPolicyError, enforce_path_policy

mcp = FastMCP("local-role-mcp")


# ===================================================================
# Tools: health & metadata
# ===================================================================
@mcp.tool()
def healthcheck() -> dict[str, Any]:
    """Return server and configuration health."""
    config, error = config_mod.safe_load_config()
    if error:
        return {
            "server": "local-role-mcp",
            "workspace_root": str(sync_mod.WORKSPACE_ROOT),
            "status": "error",
            "error": error,
        }
    return {
        "server": "local-role-mcp",
        "workspace_root": str(sync_mod.WORKSPACE_ROOT),
        "catalog_version": config.get("catalog_version"),
        "roles_count": len(config.get("roles", {})),
        "status": "ok",
    }


@mcp.tool()
@enforce_path_policy
def get_catalog_metadata() -> dict[str, Any]:
    """Return catalog metadata and role count for version traceability."""
    config, error = config_mod.safe_load_config()
    if error:
        return {"error": error}
    return {
        "catalog_version": config.get("catalog_version"),
        "roles_count": len(config.get("roles", {})),
        "config_path": str(config_mod.CONFIG_PATH),
    }


# ===================================================================
# Tools: repo listing
# ===================================================================
@mcp.tool()
@enforce_path_policy
def list_managed_repos() -> dict[str, Any]:
    """List repositories considered managed (folders with a .github directory)."""
    try:
        repos = sync_mod.discover_repos_with_github()
        return {"count": len(repos), "repos": repos}
    except PathPolicyError as error:
        return {"error": str(error)}


# ===================================================================
# Tools: roles & workflow
# ===================================================================
@mcp.tool()
@enforce_path_policy
def list_roles() -> dict[str, Any]:
    """List available roles and summaries."""
    config, error = config_mod.safe_load_config()
    if error:
        return {"error": error}
    roles = config.get("roles", {})
    return {
        "catalog_version": config.get("catalog_version"),
        "roles": [
            {
                "role_id": rid,
                "display_name": d.get("display_name"),
                "summary": d.get("summary"),
            }
            for rid, d in roles.items()
        ],
    }


@mcp.tool()
@enforce_path_policy
def get_role(role_id: str) -> dict[str, Any]:
    """Get detailed role definition by role_id."""
    config, error = config_mod.safe_load_config()
    if error:
        return {"error": error}
    role = config.get("roles", {}).get(role_id)
    if not role:
        return {
            "error": f"Role '{role_id}' not found.",
            "available_roles": sorted(config.get("roles", {}).keys()),
        }
    return {
        "catalog_version": config.get("catalog_version"),
        "role_id": role_id,
        "display_name": role.get("display_name"),
        "summary": role.get("summary"),
        "required_sections": role.get("required_sections", []),
    }


@mcp.tool()
@enforce_path_policy
def get_workflow() -> dict[str, Any]:
    """Return mandatory execution flow and ULPIANO maxims."""
    config, error = config_mod.safe_load_config()
    if error:
        return {"error": error}
    return {
        "catalog_version": config.get("catalog_version"),
        "workflow": config.get("workflow", []),
        "ulpiano_maxims": config.get("ulpiano_maxims", []),
    }


# ===================================================================
# Tools: prompt building
# ===================================================================
@mcp.tool()
@enforce_path_policy
def build_task_prompt(
    role_id: str, problem_statement: str, context: str = ""
) -> dict[str, Any]:
    """Build a ready-to-use prompt for a selected role, including maxims and required output sections."""
    config, error = config_mod.safe_load_config()
    if error:
        return {"error": error}
    role = config.get("roles", {}).get(role_id)
    if not role:
        return {
            "error": f"Role '{role_id}' not found.",
            "available_roles": sorted(config.get("roles", {}).keys()),
        }

    prompt = {
        "role": role.get("display_name"),
        "summary": role.get("summary"),
        "problem_statement": problem_statement,
        "context": context,
        "mandatory_maxims": config.get("ulpiano_maxims", []),
        "required_output_sections": role.get("required_sections", []),
        "constraints": [
            "Plan before execution.",
            "Do not read any path containing the word secrets.",
            "Keep modifications strictly minimal.",
            "Always include testing and rollback strategy.",
            "Documentation must be in formal technical English.",
        ],
    }
    return {
        "catalog_version": config.get("catalog_version"),
        "prompt_json": prompt,
        "prompt_text": json.dumps(prompt, indent=2, ensure_ascii=False),
    }


# ===================================================================
# Tools: work item pack
# ===================================================================
@mcp.tool()
@enforce_path_policy
def generate_work_item_pack(
    role_id: str,
    problem_statement: str,
    context: str = "",
    suggested_supervisor_role_id: str = "technical_supervisor",
) -> dict[str, Any]:
    """Generate a complete pack: ticket draft, execution plan, and supervisor checklist."""
    config, error = config_mod.safe_load_config()
    if error:
        return {"error": error}

    roles = config.get("roles", {})
    role = roles.get(role_id)
    if not role:
        return {
            "error": f"Role '{role_id}' not found.",
            "available_roles": sorted(roles.keys()),
        }
    supervisor = roles.get(suggested_supervisor_role_id)
    if not supervisor:
        return {
            "error": f"Supervisor role '{suggested_supervisor_role_id}' not found.",
            "available_roles": sorted(roles.keys()),
        }
    if suggested_supervisor_role_id == role_id:
        return {
            "error": "Supervisor must be a different role from the implementing role.",
        }

    ticket_draft = {
        "title": f"[{role.get('display_name')}] {problem_statement[:80]}",
        "context": {
            "problem": problem_statement,
            "additional_context": context,
            "selected_role": role.get("display_name"),
            "catalog_version": config.get("catalog_version"),
        },
        "acceptance_criteria": [
            "Solution follows ULPIANO maxims.",
            "Only strictly necessary changes are included.",
            "Test evidence is attached.",
            "Rollback strategy is documented.",
            "Technical peer supervision is completed.",
        ],
    }
    plan = {
        "objective": problem_statement,
        "ordered_steps": [
            "Select simplest professional option among alternatives.",
            "Prepare markdown plan with scope, options, validation, and rollback.",
            "Implement minimal required changes.",
            "Execute tests and collect evidence.",
            "Update formal technical documentation in English.",
            "Submit for supervisor review and resolve findings.",
        ],
        "required_sections": role.get("required_sections", []),
        "workflow": config.get("workflow", []),
    }
    supervisor_checklist = {
        "supervisor_role": supervisor.get("display_name"),
        "checks": [
            "No unnecessary complexity introduced.",
            "No non-essential files modified.",
            "PathPolicy respected (no secrets path access).",
            "Testing evidence is reproducible.",
            "Rollback steps are explicit and practical.",
            "Pipeline impact and automation risks are addressed.",
        ],
        "decision": "Approved or Rejected with required fixes",
    }
    return {
        "catalog_version": config.get("catalog_version"),
        "role": {"role_id": role_id, "display_name": role.get("display_name")},
        "ticket_draft": ticket_draft,
        "plan": plan,
        "supervisor_checklist": supervisor_checklist,
    }


# ===================================================================
# Tools: repo sync
# ===================================================================
@mcp.tool()
@enforce_path_policy
def preview_repo_sync(
    target_repos: list[str] | None = None,
    include_templates: bool = True,
    manage_copilot_instruction: bool = True,
    action_name: str = "mcp_sync",
) -> dict[str, Any]:
    """Preview prompt synchronization into .github/prompts for repos with .github. Dry-run only."""
    config, source_files, action_slug, selected_repos = sync_mod.prepare_sync(
        target_repos, include_templates, action_name
    )
    if source_files is None:
        config["mode"] = "dry-run"  # type: ignore[index]
        return config  # type: ignore[return-value]

    summary: dict[str, int] = {
        "create": 0, "update": 0, "unchanged": 0,
        "instruction_create": 0, "instruction_update": 0, "instruction_unchanged": 0,
        "repos_with_guide_files": 0,
        "log_actions": 0, "plan_file_create": 0, "plan_file_unchanged": 0, "steps_actions": 0,
        "repos_evaluated": 0, "repos_skipped": 0,
    }
    repo_reports: list[dict[str, Any]] = []

    for repo_name in selected_repos:
        PathPolicy.assert_allowed_text(repo_name, "repo_name")
        repo_path = sync_mod.WORKSPACE_ROOT / repo_name
        PathPolicy.assert_allowed_path(repo_path, "repo_path")
        github_dir = repo_path / ".github"
        prompts_dest_dir = github_dir / "prompts"

        if not github_dir.exists() or not github_dir.is_dir():
            summary["repos_skipped"] += 1
            repo_reports.append({"repo": repo_name, "status": "skipped", "reason": "missing .github directory", "planned_changes": []})
            continue

        prompt_actions = sync_mod.classify_prompt_files(source_files, prompts_dest_dir)
        for pa in prompt_actions:
            summary[pa["action"]] += 1
        planned_changes = [{"action": pa["action"], "source": str(pa["source"]), "destination": str(pa["destination"])} for pa in prompt_actions]

        guide_files = sync_mod.find_copilot_guide_files(repo_path)
        guide_files_rel = [str(p.relative_to(repo_path)) for p in guide_files]
        if guide_files_rel:
            summary["repos_with_guide_files"] += 1

        copilot_instruction_plan: dict[str, Any] | None = None
        operation_artifacts_plan: list[dict[str, Any]] = []

        if manage_copilot_instruction:
            instr = sync_mod.classify_managed_instruction(repo_name, repo_path, github_dir, guide_files)
            instr_key = f"instruction_{instr['action']}"
            summary[instr_key] += 1
            copilot_instruction_plan = {
                "action": instr_key,
                "destination": str(instr["destination"]),
                "guide_sources": instr["guide_sources"],
                "note": "Existing guide files are preserved and used as context for managed MCP instruction.",
            }

            arts = sync_mod.classify_artifacts(github_dir, action_slug, repo_name, config)
            plan_key = "plan_file_create" if arts["plan_file_action"] == "create" else "plan_file_unchanged"
            summary[plan_key] += 1
            summary["log_actions"] += 1
            summary["steps_actions"] += 1
            operation_artifacts_plan = [
                {"action": "append", "destination": str(arts["log_file"]), "type": "daily_log"},
                {"action": arts["plan_file_action"], "destination": str(arts["plan_file"]), "type": "plan_file"},
                {"action": "append", "destination": str(arts["steps_file"]), "type": "steps_taken"},
            ]

        summary["repos_evaluated"] += 1
        repo_reports.append({
            "repo": repo_name, "status": "ok",
            "planned_changes": planned_changes,
            "copilot_guides": guide_files_rel,
            "copilot_instruction_plan": copilot_instruction_plan,
            "operation_artifacts_plan": operation_artifacts_plan,
        })

    return {
        "catalog_version": config.get("catalog_version"),
        "mode": "dry-run",
        "source_prompt_root": str(sync_mod.PROMPTS_SOURCE_DIR),
        "include_templates": include_templates,
        "manage_copilot_instruction": manage_copilot_instruction,
        "action_name": action_slug,
        "source_files_count": len(source_files),
        "summary": summary,
        "repos": repo_reports,
    }


@mcp.tool()
@enforce_path_policy
def apply_repo_sync(
    target_repos: list[str] | None = None,
    include_templates: bool = True,
    manage_copilot_instruction: bool = True,
    action_name: str = "mcp_sync",
) -> dict[str, Any]:
    """Apply prompt synchronization into .github/prompts and create/update MCP-managed copilot instruction file.

    Per-repo errors are caught and reported without aborting the batch.
    """
    config, source_files, action_slug, selected_repos = sync_mod.prepare_sync(
        target_repos, include_templates, action_name
    )
    if source_files is None:
        config["mode"] = "apply"  # type: ignore[index]
        return config  # type: ignore[return-value]

    summary: dict[str, int] = {
        "created": 0, "updated": 0, "unchanged": 0,
        "instruction_created": 0, "instruction_updated": 0, "instruction_unchanged": 0,
        "plan_created": 0, "plan_unchanged": 0,
        "steps_entries_appended": 0, "log_entries_appended": 0,
        "repos_evaluated": 0, "repos_skipped": 0, "repos_errored": 0,
    }
    repo_reports: list[dict[str, Any]] = []

    for repo_name in selected_repos:
        try:
            _apply_single_repo(
                repo_name, source_files, action_slug, config,
                manage_copilot_instruction, summary, repo_reports,
            )
        except Exception as exc:
            summary["repos_errored"] += 1
            repo_reports.append({"repo": repo_name, "status": "error", "error": str(exc)})

    return {
        "catalog_version": config.get("catalog_version"),
        "mode": "apply",
        "include_templates": include_templates,
        "manage_copilot_instruction": manage_copilot_instruction,
        "action_name": action_slug,
        "summary": summary,
        "repos": repo_reports,
    }


def _apply_single_repo(
    repo_name: str,
    source_files: list[Path],
    action_slug: str,
    config: dict[str, Any],
    manage_copilot_instruction: bool,
    summary: dict[str, int],
    repo_reports: list[dict[str, Any]],
) -> None:
    """Apply sync for one repo — extracted for readability and error isolation."""
    PathPolicy.assert_allowed_text(repo_name, "repo_name")
    repo_path = sync_mod.WORKSPACE_ROOT / repo_name
    github_dir = repo_path / ".github"
    prompts_dest_dir = github_dir / "prompts"

    if not github_dir.exists() or not github_dir.is_dir():
        summary["repos_skipped"] += 1
        repo_reports.append({"repo": repo_name, "status": "skipped", "reason": "missing .github directory"})
        return

    prompts_dest_dir.mkdir(parents=True, exist_ok=True)

    repo_changes: list[dict[str, Any]] = []
    for source_file in source_files:
        relative_path = source_file.relative_to(sync_mod.PROMPTS_SOURCE_DIR)
        dest = prompts_dest_dir / relative_path
        dest.parent.mkdir(parents=True, exist_ok=True)

        action = sync_mod.classify_sync_action(source_file, dest)
        if action in ("create", "update"):
            dest.write_text(source_file.read_text(encoding="utf-8"), encoding="utf-8")
            summary["created" if action == "create" else "updated"] += 1
        else:
            summary["unchanged"] += 1
        repo_changes.append({"action": action, "source": str(source_file), "destination": str(dest)})

    guides = sync_mod.find_copilot_guide_files(repo_path)
    guide_sources = [str(p.relative_to(repo_path)) for p in guides]
    copilot_instruction_result: dict[str, Any] | None = None
    operation_artifacts: list[dict[str, Any]] = []

    if manage_copilot_instruction:
        instr = sync_mod.classify_managed_instruction(repo_name, repo_path, github_dir, guides)
        dest_instr: Path = instr["destination"]
        instr_action: str = instr["action"]

        if instr_action in ("create", "update"):
            dest_instr.write_text(instr["content"], encoding="utf-8")
            summary[f"instruction_{instr_action}d"] += 1
            label = f"instruction_{instr_action}d"
        else:
            summary["instruction_unchanged"] += 1
            label = "instruction_unchanged"

        copilot_instruction_result = {
            "action": label,
            "destination": str(dest_instr),
            "guide_sources": instr["guide_sources"],
            "policy": "existing guides preserved; MCP-managed instruction complements guides",
        }

        # Operational artifacts
        arts = sync_mod.classify_artifacts(github_dir, action_slug, repo_name, config)
        arts["log_file"].parent.mkdir(parents=True, exist_ok=True)
        log_line = (
            f"[{datetime.now().isoformat(timespec='seconds')}] "
            f"action=apply_repo_sync repo={repo_name} "
            f"plan=Plan_{action_slug} catalog={config.get('catalog_version')}"
        )
        helpers_mod.append_line(arts["log_file"], log_line)
        summary["log_entries_appended"] += 1
        operation_artifacts.append({"type": "daily_log", "action": "append", "destination": str(arts["log_file"])})

        arts["plan_dir"].mkdir(parents=True, exist_ok=True)
        if arts["plan_file_action"] == "create":
            arts["plan_file"].write_text(
                helpers_mod.build_plan_template(repo_name, action_slug, config.get("catalog_version", "unknown")),
                encoding="utf-8",
            )
            summary["plan_created"] += 1
            plan_result = "create"
        else:
            summary["plan_unchanged"] += 1
            plan_result = "unchanged"
        operation_artifacts.append({"type": "plan_file", "action": plan_result, "destination": str(arts["plan_file"])})

        if not arts["steps_file"].exists():
            arts["steps_file"].write_text(helpers_mod.build_steps_header(repo_name, action_slug), encoding="utf-8")
        steps_line = (
            f"- {datetime.now().isoformat(timespec='seconds')} | "
            f"action=apply_repo_sync repo={repo_name} prompts_synced={len(repo_changes)}"
        )
        helpers_mod.append_line(arts["steps_file"], steps_line)
        summary["steps_entries_appended"] += 1
        operation_artifacts.append({"type": "steps_taken", "action": "append", "destination": str(arts["steps_file"])})

    summary["repos_evaluated"] += 1
    repo_reports.append({
        "repo": repo_name, "status": "ok",
        "prompt_changes": repo_changes,
        "copilot_guides": guide_sources,
        "copilot_instruction": copilot_instruction_result,
        "operation_artifacts": operation_artifacts,
    })


if __name__ == "__main__":
    mcp.run()
