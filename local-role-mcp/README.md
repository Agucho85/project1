# local-role-mcp — Installation & Operations Runbook

> **Version**: 1.1.0  
> **Last updated**: 2026-03-03  
> **Audience**: KafkaOps / Platform Engineering team members  
> **Scope**: Install, configure, operate, and troubleshoot the local-role-mcp server on Windows (VS Code) and macOS

---

## Table of Contents

1. [Overview](#1-overview)
2. [Architecture](#2-architecture)
3. [Prerequisites](#3-prerequisites)
4. [Installation — Windows](#4-installation--windows)
5. [Installation — macOS](#5-installation--macos)
6. [VS Code MCP Registration](#6-vs-code-mcp-registration)
7. [Activate the MCP Server](#7-activate-the-mcp-server)
8. [Available Tools Reference](#8-available-tools-reference)
9. [Usage Examples (Copilot Chat)](#9-usage-examples-copilot-chat)
10. [Role Catalog Management](#10-role-catalog-management)
11. [Prompt Sync Workflow](#11-prompt-sync-workflow)
12. [Security Policy](#12-security-policy)
13. [Operational Artifacts](#13-operational-artifacts)
14. [Project Structure](#14-project-structure)
15. [Running Tests](#15-running-tests)
16. [Troubleshooting](#16-troubleshooting)
17. [Changelog](#17-changelog)

---

## 1. Overview

`local-role-mcp` is a local MCP (Model Context Protocol) server that provides GitHub Copilot with structured role-based workflow tools. It enforces professional engineering standards (ULPIANO maxims) across all interactions.

### What it does

- Exposes **10 MCP tools** that Copilot can call directly from chat
- Manages **6 professional roles** (Platform Architect, DevOps, Automation, Kafka, Scrum, Supervisor)
- Enforces **11 ULPIANO maxims** as global engineering rules
- Syncs role prompts across **all managed repositories** (folders with `.github`)
- Creates MCP-managed Copilot instructions that **complement** (never replace) existing repo guides
- Enforces **PathPolicy**: blocks any operation touching paths containing `secrets`
- Generates **operational artifacts**: daily logs, plans, and step tracking per repo

---

## 2. Architecture

```
┌─────────────────────────────────────────────────────────┐
│  VS Code + GitHub Copilot Chat                          │
│  ┌───────────────────────────────────────────────────┐  │
│  │  .vscode/mcp.json  →  registers local-role-mcp    │  │
│  └────────────────┬──────────────────────────────────┘  │
│                   │ stdio (MCP protocol)                 │
│  ┌────────────────▼──────────────────────────────────┐  │
│  │  local-role-mcp/src/server.py  (FastMCP)          │  │
│  │  ├── policy.py   — PathPolicy + exceptions        │  │
│  │  ├── config.py   — YAML catalog loading           │  │
│  │  ├── helpers.py  — Utilities (slug, sha256, etc.) │  │
│  │  └── sync.py     — Multi-repo sync logic          │  │
│  └────────────────┬──────────────────────────────────┘  │
│                   │                                      │
│  ┌────────────────▼──────────────────────────────────┐  │
│  │  config/roles.yaml  — Role catalog (v1.1.0)       │  │
│  │  prompts/           — Source prompt files          │  │
│  └───────────────────────────────────────────────────┘  │
│                   │ apply_repo_sync                       │
│  ┌────────────────▼──────────────────────────────────┐  │
│  │  repo-1/.github/prompts/       (synced prompts)   │  │
│  │  repo-1/.github/copilot-instructions.mcp.md       │  │
│  │  repo-1/.github/Plan_<action>/Plan.md             │  │
│  │  repo-1/.github/log/copilot_log_YYYY-MM-DD.log   │  │
│  │  ...                                               │  │
│  │  repo-N/.github/prompts/       (synced prompts)   │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

---

## 3. Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | >= 3.11 | 3.12 or 3.13 recommended |
| VS Code | Latest stable | Must support MCP servers |
| GitHub Copilot | Active subscription | Copilot Chat required |
| Git | Any recent version | For cloning the workspace |

---

## 4. Installation — Windows

### Step 1: Clone the workspace

```powershell
cd C:\Users\<your-user>\Documents
git clone <workspace-repo-url> MasteryRepositories
cd MasteryRepositories
```

### Step 2: Verify Python

```powershell
python --version
# Expected: Python 3.11+ (3.12 or 3.13 recommended)
```

If Python is not installed, download from [python.org](https://www.python.org/downloads/). During installation, **check "Add Python to PATH"**.

### Step 3: Create virtual environment

```powershell
cd C:\Users\<your-user>\Documents\MasteryRepositories
python -m venv .venv
```

### Step 4: Activate virtual environment

```powershell
.venv\Scripts\activate
```

> **Note**: If you get an execution policy error, run PowerShell as Administrator and execute:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

### Step 5: Install dependencies

```powershell
pip install -r local-role-mcp\requirements.txt
```

### Step 6: Verify installation

```powershell
python -c "import mcp; import yaml; print('OK')"
```

Expected output: `OK`

### Step 7: Run tests

```powershell
cd local-role-mcp
python -m pytest tests\test_server.py -v
```

Expected: `32 passed`

### Step 8: Verify server starts

```powershell
python local-role-mcp\src\server.py
```

The server will start and wait for MCP connections via stdio. Press `Ctrl+C` to stop.

---

## 5. Installation — macOS

### Step 1: Clone and navigate

```bash
cd ~/Documents
git clone <workspace-repo-url> MasteryRepositories
cd MasteryRepositories
```

### Step 2: Create virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install dependencies

```bash
pip install -r local-role-mcp/requirements.txt
```

### Step 4: Run tests

```bash
cd local-role-mcp
python -m pytest tests/test_server.py -v
```

Expected: `32 passed`

---

## 6. VS Code MCP Registration

Create the file `.vscode/mcp.json` **in the workspace root** (not inside `local-role-mcp/`).

### Windows

File: `C:\Users\<your-user>\Documents\MasteryRepositories\.vscode\mcp.json`

```jsonc
{
  "mcpServers": {
    "local-role-mcp": {
      "command": "${workspaceFolder}/.venv/Scripts/python.exe",
      "args": [
        "${workspaceFolder}/local-role-mcp/src/server.py"
      ]
    }
  }
}
```

### macOS

File: `~/Documents/MasteryRepositories/.vscode/mcp.json`

```jsonc
{
  "mcpServers": {
    "local-role-mcp": {
      "command": "${workspaceFolder}/.venv/bin/python",
      "args": [
        "${workspaceFolder}/local-role-mcp/src/server.py"
      ]
    }
  }
}
```

> **Key difference**: Windows uses `.venv/Scripts/python.exe`, macOS uses `.venv/bin/python`.

---

## 7. Activate the MCP Server

1. Open the `MasteryRepositories` folder in VS Code
2. Reload the window: `Ctrl+Shift+P` (Windows) or `Cmd+Shift+P` (macOS) → type **"Reload Window"** → Enter
3. Open Copilot Chat (`Ctrl+Shift+I` or `Cmd+Shift+I`)
4. Verify the MCP is active by asking Copilot:

   > "Run healthcheck"

   Expected response includes:
   ```json
   {
     "server": "local-role-mcp",
     "status": "ok",
     "catalog_version": "1.1.0",
     "roles_count": 6
   }
   ```

If you see `status: "error"`, check the [Troubleshooting](#16-troubleshooting) section.

---

## 8. Available Tools Reference

| Tool | Description | Parameters |
|---|---|---|
| `healthcheck` | Server and config health status | None |
| `list_managed_repos` | List repos with `.github` directory | None |
| `list_roles` | List all available roles with summaries | None |
| `get_role` | Get detailed role definition | `role_id` (string) |
| `get_workflow` | Return workflow steps + ULPIANO maxims | None |
| `build_task_prompt` | Build a ready-to-use prompt for a role | `role_id`, `problem_statement`, `context` (optional) |
| `generate_work_item_pack` | Generate ticket + plan + supervisor checklist | `role_id`, `problem_statement`, `context`, `suggested_supervisor_role_id` |
| `get_catalog_metadata` | Return catalog version and role count | None |
| `preview_repo_sync` | Dry-run: preview what sync would do | `target_repos` (optional list), `include_templates`, `manage_copilot_instruction`, `action_name` |
| `apply_repo_sync` | Apply prompt sync to repos | Same as preview |

### Role IDs

| Role ID | Display Name |
|---|---|
| `platform_architect` | Platform Architect (Multi-Repo & Bullet Train Specialist) |
| `devops_pragmatic` | Pragmatic DevOps (Automation Overkill & Zero Waste) |
| `extreme_automation_architect` | Extreme Automation Architect |
| `data_integrity_guardian` | Data Integrity Guardian (Kafka & Confluent Expert) |
| `scrum_master` | Scrum Master (Technical Ticket Orchestrator) |
| `technical_supervisor` | Technical Supervisor Mentor |

---

## 9. Usage Examples (Copilot Chat)

### Check server health

> "Run a healthcheck on the MCP server"

### List available roles

> "What roles are available?"

### Build a task prompt

> "Build a task prompt using the devops_pragmatic role for: migrate Helm chart from v2 to v3 in mastermind-release"

### Generate a complete work item pack

> "Generate a work item pack with the data_integrity_guardian role for: implement dead letter queue for failed consumer messages in kafka-hub-bridge"

### Preview prompt sync (dry-run)

> "Preview what would happen if we sync prompts to all repos"

### Sync prompts to specific repos

> "Apply prompt sync only to confluent-gateway and kafka-ops"

### Sync prompts to all repos

> "Sync all prompts to every managed repo"

### Check what repos are managed

> "List all managed repos"

### Update prompts after editing a role file

After editing files in `prompts/`:

> "Preview the sync — I changed the platform architect prompt"

Then if the preview looks correct:

> "Apply the sync"

---

## 10. Role Catalog Management

The role catalog lives in `local-role-mcp/config/roles.yaml`.

### Add a new role

Add a new entry under `roles:`:

```yaml
roles:
  # ... existing roles ...

  my_new_role:
    display_name: "My New Role Name"
    summary: "Short description of what this role does."
    required_sections:
      - Problem Framing
      - Execution Plan
      - Testing Strategy
      - Rollback Plan
```

No code changes needed — the server picks it up automatically.

### Edit ULPIANO maxims

Edit the `ulpiano_maxims:` list in `roles.yaml`. Changes take effect on the next tool call.

### Edit workflow steps

Edit the `workflow:` list in `roles.yaml`.

### Bump catalog version

Update `catalog_version:` in `roles.yaml` and document changes in `config/CHANGELOG.md`.

### Add or edit prompt files

Source prompts live in `prompts/` (workspace root, not inside `local-role-mcp/`):

```
prompts/
├── 00-ULPIANO-MAXIMS.md
├── 01-role-platform-architect.md
├── 02-role-devops-pragmatic.md
├── 03-role-extreme-automation-architect.md
├── 04-role-kafka-data-integrity-guardian.md
├── 05-role-scrum-master-ticket-writer.md
├── 06-role-technical-supervisor-mentor.md
├── 07-workflow-orchestrator.md
├── README.md
└── templates/
    ├── plan-template.md
    └── ticket-template.md
```

After editing or adding files here, run `preview_repo_sync` → `apply_repo_sync` to propagate to all repos.

---

## 11. Prompt Sync Workflow

### How it works

1. **Source**: Files in `prompts/` (workspace root)
2. **Destination**: Each repo's `.github/prompts/` directory
3. **Comparison**: SHA-256 hash — only changed files are updated
4. **Supported extensions**: `.md`, `.yaml`, `.yml`, `.json`, `.txt`

### Sync actions

| Action | Meaning |
|---|---|
| `create` | File doesn't exist in the repo yet |
| `update` | File exists but content differs (SHA-256 mismatch) |
| `unchanged` | File exists with identical content |

### Safe Copilot instruction policy

The sync creates a **complementary** MCP-managed file:

- **Created**: `.github/copilot-instructions.mcp.md`
- **Never touched**: existing guides in any of these locations:
  - `.github/copilot-instructions.md`
  - `.vscode/copilot-instructions.md`
  - `.copilot/instructions.md`
  - Any file under `.copilot/`

The managed file lists detected guide sources so Copilot knows to use both.

### Recommended flow

```
1. Edit files in prompts/
2. In Copilot chat: "Preview the prompt sync"
3. Review the dry-run report (creates, updates, unchanged per repo)
4. In Copilot chat: "Apply the prompt sync"
5. Verify with: "List managed repos" or check files directly
```

---

## 12. Security Policy

### PathPolicy

All tools enforce a central `PathPolicy`:

- **Blocked keyword**: `secrets`
- **Scope**: Any tool parameter containing `path`, `file`, `dir`, `directory`, or `repo` is checked
- **Also checked**: List elements (e.g., `target_repos=["my-secrets-repo"]` → blocked)
- **Result**: `PathPolicyError` with a clear message — the operation is refused

### What is NOT allowed

- Reading files from paths containing `secrets`
- Syncing prompts to repos with `secrets` in the name
- Any future tool is automatically protected by the `@enforce_path_policy` decorator

---

## 13. Operational Artifacts

When `apply_repo_sync` runs with `manage_copilot_instruction=True`, it creates:

### Daily log

```
.github/log/copilot_log_2026-03-03.log
```

Content: timestamped entries with action, repo, plan, and catalog version.

### Plan file

```
.github/Plan_<action_slug>/Plan.md
```

A markdown template with sections: Objective, Scope, Ordered Steps, Validation. Created once, never overwritten.

### Steps taken

```
.github/Plan_<action_slug>/Steps_taken.md
```

Timestamped log of each sync operation. Appended on every apply.

### Action slug normalization

The `action_name` parameter is normalized:

| Input | Slug |
|---|---|
| `"mcp_sync"` | `mcp_sync` |
| `"feature kafka gateway"` | `feature_kafka_gateway` |
| `"BUG-fix #123"` | `BUG_fix__123` |

---

## 14. Project Structure

```
local-role-mcp/
├── config/
│   ├── roles.yaml              # Role catalog (6 roles, 11 maxims, 7 workflow steps)
│   └── CHANGELOG.md            # Versioned change history
├── src/
│   ├── server.py               # MCP tool definitions (FastMCP entry point)
│   ├── policy.py               # PathPolicy, exceptions, enforce_path_policy decorator
│   ├── config.py               # YAML loading + schema validation
│   ├── helpers.py              # Utilities (slugify, sha256, append_line, templates)
│   └── sync.py                 # Multi-repo sync logic (discover, classify, prepare)
├── tests/
│   └── test_server.py          # 32 tests covering all modules
├── scripts/
│   └── preview_sync.py         # Optional CLI preview script
├── docs/
│   └── multi-repo-automation-plan.md
├── requirements.txt            # mcp>=1.11.0, PyYAML>=6.0.1, pytest>=8.3.0
├── mcp-server.example.json     # Example MCP registration
└── README.md                   # This file
```

---

## 15. Running Tests

### Run all tests

```bash
# macOS
cd local-role-mcp && python -m pytest tests/test_server.py -v

# Windows
cd local-role-mcp && python -m pytest tests\test_server.py -v
```

Expected: **32 passed**

### Test coverage areas

| Area | Tests |
|---|---|
| PathPolicy | 4 tests — blocks secrets keyword, allows free text, checks kwargs and list elements |
| Config loading | 2 tests — schema validation, extra field preservation |
| Helpers | 4 tests — slugify, append_line (create + append), prompt extensions |
| Sync logic | 5 tests — copilot guide discovery, managed instruction rendering, prepare_sync errors |
| MCP tools | 10 tests — healthcheck, list_roles, get_role, get_workflow, build_task_prompt, work item pack, catalog metadata |
| Repo sync | 5 tests — preview dry-run, target filtering, apply with guides, artifacts creation, error resilience |
| Edge cases | 2 tests — bad config handling, unknown role errors |

---

## 16. Troubleshooting

### MCP server not appearing in Copilot

| Symptom | Solution |
|---|---|
| Tools not available in chat | Reload VS Code window (`Ctrl+Shift+P` → "Reload Window") |
| `mcp.json` not detected | Verify file is at `<workspace>/.vscode/mcp.json` (not inside `local-role-mcp/`) |
| Python not found | Check the path in `mcp.json` — Windows: `.venv/Scripts/python.exe`, macOS: `.venv/bin/python` |

### healthcheck returns error

| Error message | Solution |
|---|---|
| `"roles.yaml not found"` | Check `local-role-mcp/config/roles.yaml` exists |
| `"Missing required key: catalog_version"` | Add `catalog_version: "1.1.0"` to top of `roles.yaml` |
| `"Missing required key: ulpiano_maxims"` | Ensure `ulpiano_maxims:` list exists in `roles.yaml` |
| `"Role 'X' missing required field: display_name"` | Add `display_name:` to the role definition |

### preview_repo_sync shows 0 repos

- Ensure target repos have a `.github/` directory
- Run `list_managed_repos` to see what the server detects

### apply_repo_sync shows "skipped" for a repo

- The repo exists but its `.github/` directory is missing
- Create it: `mkdir <repo>/.github`

### Tests fail after editing code

```bash
cd local-role-mcp
python -m pytest tests/test_server.py -v
```

Check the failure output. Most common cause: import errors if a function was renamed or moved.

### PowerShell execution policy error (Windows)

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Virtual environment not activating (Windows)

```powershell
# Use the full path
C:\Users\<user>\Documents\MasteryRepositories\.venv\Scripts\activate
```

### pip install fails behind corporate proxy

```powershell
pip install --trusted-host pypi.org --trusted-host pypi.python.org --trusted-host files.pythonhosted.org -r local-role-mcp\requirements.txt
```

---

## 17. Changelog

See [config/CHANGELOG.md](config/CHANGELOG.md) for the full versioned history.

### Current: v1.1.0 (2026-03-03)

- 3 bug fixes (PathPolicy, relative paths, append mode)
- 5 design improvements (per-repo error handling, DRY refactor, extensible schema, full `.copilot/` support, multi-format prompts)
- 32 tests (up from 11)
- Modular architecture (5 source files instead of 1 monolith)
- Deployed to 24 managed repositories

### v1.0.0 (2026-03-03)

- Initial release with 10 tools, schema validation, PathPolicy, and multi-repo sync
