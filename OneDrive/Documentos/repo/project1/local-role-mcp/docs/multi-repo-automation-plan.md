# Multi-Repo Automation Plan (MCP + Prompts)

## Objective
Automate propagation and synchronization of role prompts and MCP usage guidelines across all repositories in the workspace that contain a `.github` directory.

## Scope
- Identify eligible repositories by `.github` presence.
- Sync prompts into `.github/prompts/`.
- Ensure each repo has a compatible `copilot-instructions` baseline.
- Keep role catalog and prompts versioned and traceable.
- Detect and account for `.copilot` folder artifacts as repository-specific guidance sources.

## Non-Goals
- No direct changes to CI/CD workflows unless explicitly approved.
- No repository content changes outside `.github/` and optional docs references.

## Phased Approach

### Phase 1: Discovery and Safety
1. Discover repos by `.github` presence.
2. Exclude any path containing `secrets`.
3. Detect existing Copilot guidance files in `.github`, `.vscode`, and `.copilot`.
4. Produce a dry-run report (what would be copied/updated).

### Phase 2: Standardized Layout
Per repo, standardize:
- `.github/prompts/` for role prompts.
- `.github/copilot-instructions.mcp.md` as MCP-managed complementary instruction file.
- Preserve existing `.github/copilot-instructions.md`, `.vscode/copilot-instructions.md`, and `.copilot/**` files as guide sources.
- Optional `.github/prompts/VERSION` file with catalog version.

### Phase 3: Sync Mechanism
Implement one idempotent sync command (script or MCP tool):
- Source of truth: central prompt pack + catalog version.
- Copy/update only changed files.
- Preserve repo-specific custom sections via markers.

### Phase 4: Validation and Governance
- Validate prompt file integrity after sync.
- Generate summary report: updated repos, skipped repos, reasons.
- Require technical review for batch updates.

## Technical Options

### Option A (Recommended): Script-based sync (simple and robust)
- A single script in `local-role-mcp` scans repos and updates `.github/prompts/`.
- Fast to implement, transparent, easy rollback.

### Option B: MCP tool-based sync
- Add MCP tools: `preview_repo_sync` and `apply_repo_sync`.
- Better integration in conversational workflows.
- Slightly higher implementation complexity.

## Rollback Strategy
- Before each repo update, create a local backup map (file hash snapshot).
- To rollback, restore previous versions from snapshot.
- Keep per-run log for traceability.

## Acceptance Criteria
- Dry-run works with zero write operations.
- Apply mode updates `.github/prompts/` and `.github/copilot-instructions.mcp.md` only.
- `secrets` path policy enforced.
- Existing `.github/.vscode/.copilot` guide files are never overwritten.
- Report includes repo count, changed files, skipped repos.
- Documentation updated with usage and rollback.

## Next Implementation Increment
1. Add `preview_repo_sync` MCP tool (read-only).
2. Add `apply_repo_sync` MCP tool (write mode with safeguards).
3. Add tests for dry-run/apply behavior.
