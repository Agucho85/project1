#!/usr/bin/env python3
"""Run preview_repo_sync and print a compact summary."""
import sys, json, os

os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")
sys.path.insert(0, "src")

from server import preview_repo_sync

result = preview_repo_sync()

print("=== SUMMARY ===")
print(json.dumps(result.get("summary", {}), indent=2))
print()
print("Catalog version:", result.get("catalog_version"))
print("Mode:", result.get("mode"))
print("Source files:", result.get("source_files_count"))
print("Action:", result.get("action_name"))
print("Templates included:", result.get("include_templates"))
print("Manage copilot instruction:", result.get("manage_copilot_instruction"))
print()

print("=== REPOS (status | instruction | create:update:unchanged | name) ===")
for r in result.get("repos", []):
    guides = r.get("copilot_guides", [])
    guides_info = " (guides: %d)" % len(guides) if guides else ""
    instr = r.get("copilot_instruction_plan", {})
    instr_action = instr.get("action", "-") if instr else "-"
    changes = r.get("planned_changes", [])
    creates = sum(1 for c in changes if c["action"] == "create")
    updates = sum(1 for c in changes if c["action"] == "update")
    unchanged = sum(1 for c in changes if c["action"] == "unchanged")
    print("  %-8s | %-22s | c:%d u:%d n:%d | %s%s" % (
        r["status"], instr_action, creates, updates, unchanged, r["repo"], guides_info
    ))
