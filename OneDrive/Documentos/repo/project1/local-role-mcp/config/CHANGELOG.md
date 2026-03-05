# Role Catalog Changelog

## 1.1.0 - 2026-03-03 (Audit Revision)
### Bug Fixes
- **BUG-1**: `enforce_path_policy` positional-string dead branch removed; kwargs now include "repo" token and check `list[str]` elements.
- **BUG-2**: `_build_managed_copilot_instruction` renders guide paths relative to the repository root instead of absolute.
- **BUG-3**: `_append_line` uses file-append mode instead of read-rewrite.

### Design Fixes
- **DEF-1**: `apply_repo_sync` wraps per-repo logic in try/except; a failing repo is reported without aborting the batch.
- **DEF-2**: Shared helpers (`_prepare_sync`, `_classify_prompt_files`, `_classify_managed_instruction`, `_classify_artifacts`) eliminate duplication between preview and apply.
- **DEF-3**: `_validate_roles` preserves extra YAML fields for extensibility.
- **DEF-4**: `_find_copilot_guide_files` includes all files under `.copilot/` regardless of extension.
- **DEF-5**: `_list_source_prompt_files` supports `.md`, `.yaml`, `.yml`, `.json`, `.txt`.

### Tests
- Expanded test suite from 11 to 32 tests covering all bugs, design fixes, and previously untested tools.

### Other
- `mcp-server.example.json` now uses `${workspaceFolder}` instead of hardcoded path.

## 1.0.0 - 2026-03-03
- Added `catalog_version` to role catalog.
- Standardized maxims key to `ulpiano_maxims`.
- Introduced startup schema validation with clear error messages.
- Added central `PathPolicy` enforcement for present/future tools.
- Added `generate_work_item_pack` tool (ticket draft + plan + supervisor checklist).
- Added `get_catalog_metadata` tool for traceability.
