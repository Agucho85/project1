"""Expanded test suite for local-role-mcp (modular layout).

32 tests covering: policy, config, helpers, sync, and server MCP tools.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Ensure src/ is importable
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

# Module imports — grouped by module
import config as config_mod
import helpers as helpers_mod
import policy as policy_mod
import server as server_mod
import sync as sync_mod


# ===================================================================
# policy.py
# ===================================================================
def test_path_policy_blocks_secrets_keyword() -> None:
    with pytest.raises(policy_mod.PathPolicyError):
        policy_mod.PathPolicy.assert_allowed_text("/tmp/secrets/data", "test_path")


def test_enforce_path_policy_blocks_secrets_in_target_repos_kwarg() -> None:
    @policy_mod.enforce_path_policy
    def dummy_fn(target_repos: list[str] | None = None) -> str:
        return "ok"

    with pytest.raises(policy_mod.PathPolicyError):
        dummy_fn(target_repos=["my-secrets-repo"])
    assert dummy_fn(target_repos=["clean-repo"]) == "ok"


def test_enforce_path_policy_allows_secrets_in_free_text_positional() -> None:
    @policy_mod.enforce_path_policy
    def dummy_fn(problem: str) -> str:
        return problem

    assert dummy_fn("Handle secrets rotation") == "Handle secrets rotation"


def test_enforce_path_policy_blocks_path_kwarg() -> None:
    @policy_mod.enforce_path_policy
    def dummy_fn(file_path: str = "") -> str:
        return "ok"

    with pytest.raises(policy_mod.PathPolicyError):
        dummy_fn(file_path="/tmp/secrets/data.yaml")


# ===================================================================
# config.py
# ===================================================================
def test_load_config_contains_catalog_version_and_roles() -> None:
    cfg = config_mod.load_config()
    assert isinstance(cfg["catalog_version"], str)
    assert cfg["catalog_version"]
    assert "roles" in cfg
    assert "platform_architect" in cfg["roles"]


def test_validate_roles_preserves_extra_fields() -> None:
    raw_roles = {
        "test_role": {
            "display_name": "Test Role",
            "summary": "For testing.",
            "required_sections": ["Section A"],
            "technologies": ["AKS", "Helm"],
            "seniority": "Staff",
        }
    }
    validated = config_mod._validate_roles(raw_roles)
    role = validated["test_role"]
    assert role["technologies"] == ["AKS", "Helm"]
    assert role["seniority"] == "Staff"
    assert role["display_name"] == "Test Role"


# ===================================================================
# helpers.py
# ===================================================================
def test_slugify_action_name_handles_special_chars() -> None:
    assert helpers_mod.slugify_action_name("Hello World!") == "hello_world"
    assert helpers_mod.slugify_action_name("  ") == "mcp_sync"
    assert helpers_mod.slugify_action_name("a-b_c") == "a_b_c"
    assert helpers_mod.slugify_action_name("---") == "mcp_sync"


def test_prompt_extensions_constant_is_set() -> None:
    assert ".md" in helpers_mod.PROMPT_EXTENSIONS
    assert ".yaml" in helpers_mod.PROMPT_EXTENSIONS
    assert ".yml" in helpers_mod.PROMPT_EXTENSIONS
    assert ".json" in helpers_mod.PROMPT_EXTENSIONS
    assert ".txt" in helpers_mod.PROMPT_EXTENSIONS


def test_append_line_appends_without_rewriting(tmp_path: Path) -> None:
    log = tmp_path / "test.log"
    log.write_text("line1\n", encoding="utf-8")
    helpers_mod.append_line(log, "line2")
    assert log.read_text(encoding="utf-8") == "line1\nline2\n"


def test_append_line_creates_if_missing(tmp_path: Path) -> None:
    log = tmp_path / "new.log"
    helpers_mod.append_line(log, "first")
    assert log.read_text(encoding="utf-8") == "first\n"


# ===================================================================
# sync.py
# ===================================================================
def test_find_copilot_guide_files_includes_dotcopilot(tmp_path: Path) -> None:
    repo = tmp_path / "repo-a"
    (repo / ".github").mkdir(parents=True)
    (repo / ".vscode").mkdir(parents=True)
    (repo / ".copilot" / "rules").mkdir(parents=True)

    (repo / ".github" / "copilot-instructions.md").write_text("g", encoding="utf-8")
    (repo / ".vscode" / "copilot-instructions.md").write_text("v", encoding="utf-8")
    (repo / ".copilot" / "rules" / "team-guidance.md").write_text("m", encoding="utf-8")
    (repo / ".copilot" / "copilot-policy.txt").write_text("t", encoding="utf-8")

    guides = sync_mod.find_copilot_guide_files(repo)
    guides_rel = {str(p.relative_to(repo)) for p in guides}
    assert ".github/copilot-instructions.md" in guides_rel
    assert ".vscode/copilot-instructions.md" in guides_rel
    assert ".copilot/rules/team-guidance.md" in guides_rel
    assert ".copilot/copilot-policy.txt" in guides_rel


def test_find_copilot_guide_files_finds_yaml_in_dotcopilot(tmp_path: Path) -> None:
    repo = tmp_path / "repo-yaml"
    (repo / ".copilot" / "rules").mkdir(parents=True)
    (repo / ".copilot" / "rules" / "policy.yaml").write_text("k: v", encoding="utf-8")
    (repo / ".copilot" / "config.json").write_text("{}", encoding="utf-8")

    guides = sync_mod.find_copilot_guide_files(repo)
    guides_rel = {str(p.relative_to(repo)) for p in guides}
    assert ".copilot/rules/policy.yaml" in guides_rel
    assert ".copilot/config.json" in guides_rel


def test_managed_instruction_renders_relative_paths(tmp_path: Path) -> None:
    repo = tmp_path / "my-repo"
    (repo / ".github").mkdir(parents=True)
    guide = repo / ".github" / "copilot-instructions.md"
    guide.write_text("guide", encoding="utf-8")

    content = sync_mod.build_managed_copilot_instruction("my-repo", [guide], repo)
    assert ".github/copilot-instructions.md" in content
    assert str(tmp_path) not in content


def test_list_source_prompt_files_includes_yaml(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    (prompts / "readme.md").write_text("md", encoding="utf-8")
    (prompts / "config.yaml").write_text("yaml", encoding="utf-8")
    (prompts / "data.json").write_text("{}", encoding="utf-8")
    (prompts / "notes.txt").write_text("txt", encoding="utf-8")
    (prompts / "image.png").write_bytes(b"\x89PNG")

    monkeypatch.setattr(sync_mod, "PROMPTS_SOURCE_DIR", prompts)
    files = sync_mod.list_source_prompt_files()
    names = {p.name for p in files}
    assert "readme.md" in names
    assert "config.yaml" in names
    assert "data.json" in names
    assert "notes.txt" in names
    assert "image.png" not in names


def test_prepare_sync_returns_error_on_bad_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config_mod, "CONFIG_PATH", Path("/nonexistent/roles.yaml"))
    cfg, source, slug, repos = sync_mod.prepare_sync(None, True, "x")
    assert source is None
    assert "error" in cfg


def test_prepare_sync_returns_error_on_empty_prompts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    empty = tmp_path / "empty_prompts"
    empty.mkdir()
    monkeypatch.setattr(sync_mod, "PROMPTS_SOURCE_DIR", empty)
    cfg, source, slug, repos = sync_mod.prepare_sync(None, True, "y")
    assert source is None
    assert "error" in cfg


# ===================================================================
# server.py — MCP tools
# ===================================================================
def test_healthcheck_returns_ok() -> None:
    result = server_mod.healthcheck()
    assert result["status"] == "ok"
    assert result["server"] == "local-role-mcp"
    assert "catalog_version" in result
    assert result["roles_count"] > 0


def test_healthcheck_returns_error_on_bad_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config_mod, "CONFIG_PATH", Path("/nonexistent/roles.yaml"))
    result = server_mod.healthcheck()
    assert result["status"] == "error"
    assert "error" in result


def test_list_roles_returns_all_roles() -> None:
    result = server_mod.list_roles()
    assert "roles" in result
    role_ids = {r["role_id"] for r in result["roles"]}
    assert "platform_architect" in role_ids
    assert "devops_pragmatic" in role_ids
    assert "scrum_master" in role_ids
    assert "technical_supervisor" in role_ids


def test_get_role_returns_error_for_unknown_role() -> None:
    result = server_mod.get_role(role_id="nonexistent_role")
    assert "error" in result
    assert "not found" in result["error"].lower()
    assert "available_roles" in result


def test_get_workflow_contains_expected_sections() -> None:
    result = server_mod.get_workflow()
    assert "workflow" in result
    assert isinstance(result["workflow"], list)
    assert "ulpiano_maxims" in result
    assert isinstance(result["ulpiano_maxims"], list)


def test_get_catalog_metadata_returns_version_and_count() -> None:
    result = server_mod.get_catalog_metadata()
    assert "catalog_version" in result
    assert result["roles_count"] > 0
    assert "config_path" in result


def test_build_task_prompt_for_existing_role() -> None:
    result = server_mod.build_task_prompt(
        role_id="devops_pragmatic",
        problem_statement="Improve Helm release validation",
        context="AKS + ArgoCD",
    )
    assert "prompt_json" in result
    assert result["prompt_json"]["role"]
    assert result["prompt_json"]["problem_statement"] == "Improve Helm release validation"


def test_build_task_prompt_includes_ulpiano_maxims() -> None:
    result = server_mod.build_task_prompt(
        role_id="platform_architect", problem_statement="Test problem",
    )
    prompt = result["prompt_json"]
    assert "mandatory_maxims" in prompt
    assert len(prompt["mandatory_maxims"]) > 0
    assert any("evidence" in m.lower() for m in prompt["mandatory_maxims"])


def test_build_task_prompt_error_for_unknown_role() -> None:
    result = server_mod.build_task_prompt(role_id="fake_role", problem_statement="x")
    assert "error" in result
    assert "available_roles" in result


def test_generate_work_item_pack_structure() -> None:
    result = server_mod.generate_work_item_pack(
        role_id="platform_architect",
        problem_statement="Reduce cross-repo deployment trigger latency",
        context="Affects app repo + argo manifest repo",
        suggested_supervisor_role_id="technical_supervisor",
    )
    assert "ticket_draft" in result
    assert "plan" in result
    assert "supervisor_checklist" in result
    assert result["role"]["role_id"] == "platform_architect"


def test_generate_work_item_pack_rejects_same_supervisor_role() -> None:
    result = server_mod.generate_work_item_pack(
        role_id="technical_supervisor",
        problem_statement="Review process",
        suggested_supervisor_role_id="technical_supervisor",
    )
    assert "error" in result
    assert "different role" in result["error"].lower()


def test_preview_repo_sync_returns_dry_run_summary() -> None:
    result = server_mod.preview_repo_sync()
    assert result["mode"] == "dry-run"
    assert "summary" in result
    assert "repos" in result


def test_preview_repo_sync_target_repo_filter() -> None:
    repos_result = server_mod.list_managed_repos()
    repos = repos_result.get("repos", [])
    if not repos:
        pytest.skip("No managed repos found.")
    target = repos[0]
    result = server_mod.preview_repo_sync(target_repos=[target])
    reported = [e["repo"] for e in result["repos"] if e.get("status") == "ok"]
    assert target in reported


def test_apply_repo_sync_preserves_existing_guides_and_creates_managed_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = tmp_path / "workspace"
    prompts = workspace / "prompts"
    repo = workspace / "repo-sync"

    prompts.mkdir(parents=True)
    (prompts / "00-ULPIANO-MAXIMS.md").write_text("maxims", encoding="utf-8")

    (repo / ".github").mkdir(parents=True)
    (repo / ".copilot").mkdir(parents=True)
    existing_instruction = repo / ".github" / "copilot-instructions.md"
    existing_instruction.write_text("existing guide", encoding="utf-8")
    (repo / ".copilot" / "context.md").write_text("repo context", encoding="utf-8")

    monkeypatch.setattr(sync_mod, "WORKSPACE_ROOT", workspace)
    monkeypatch.setattr(sync_mod, "PROMPTS_SOURCE_DIR", prompts)

    result = server_mod.apply_repo_sync(
        target_repos=["repo-sync"], manage_copilot_instruction=True
    )
    assert result["mode"] == "apply"
    assert (repo / ".github" / "prompts" / "00-ULPIANO-MAXIMS.md").exists()
    managed = repo / ".github" / "copilot-instructions.mcp.md"
    assert managed.exists()
    assert existing_instruction.read_text(encoding="utf-8") == "existing guide"

    managed_content = managed.read_text(encoding="utf-8")
    assert ".github/copilot-instructions.md" in managed_content
    assert ".copilot/context.md" in managed_content


def test_apply_repo_sync_creates_log_and_plan_artifacts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = tmp_path / "workspace"
    prompts = workspace / "prompts"
    repo = workspace / "repo-plan"

    prompts.mkdir(parents=True)
    (prompts / "01-role-platform-architect.md").write_text("role", encoding="utf-8")
    (repo / ".github").mkdir(parents=True)

    monkeypatch.setattr(sync_mod, "WORKSPACE_ROOT", workspace)
    monkeypatch.setattr(sync_mod, "PROMPTS_SOURCE_DIR", prompts)

    result = server_mod.apply_repo_sync(
        target_repos=["repo-plan"],
        manage_copilot_instruction=True,
        action_name="feature kafka gateway",
    )
    assert result["mode"] == "apply"
    assert result["action_name"] == "feature_kafka_gateway"

    plan_dir = repo / ".github" / "Plan_feature_kafka_gateway"
    assert (plan_dir / "Plan.md").exists()
    assert (plan_dir / "Steps_taken.md").exists()

    logs = list((repo / ".github" / "log").glob("copilot_log_*.log"))
    assert logs
    steps_content = (plan_dir / "Steps_taken.md").read_text(encoding="utf-8")
    assert "action=apply_repo_sync" in steps_content


def test_apply_repo_sync_reports_error_without_aborting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = tmp_path / "workspace"
    prompts = workspace / "prompts"
    prompts.mkdir(parents=True)
    (prompts / "00.md").write_text("test", encoding="utf-8")

    good = workspace / "repo-good"
    (good / ".github").mkdir(parents=True)

    broken = workspace / "repo-broken"
    (broken / ".github").mkdir(parents=True)
    (broken / ".github" / "prompts").write_text("blocker", encoding="utf-8")

    monkeypatch.setattr(sync_mod, "WORKSPACE_ROOT", workspace)
    monkeypatch.setattr(sync_mod, "PROMPTS_SOURCE_DIR", prompts)

    result = server_mod.apply_repo_sync(
        target_repos=["repo-good", "repo-broken"],
        manage_copilot_instruction=False,
    )
    statuses = {r["repo"]: r["status"] for r in result["repos"]}
    assert statuses.get("repo-good") == "ok"
    assert statuses.get("repo-broken") == "error"
    assert result["summary"]["repos_errored"] >= 1
