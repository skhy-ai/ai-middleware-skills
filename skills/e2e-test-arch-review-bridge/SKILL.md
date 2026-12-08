---
name: e2e-test-arch-review-bridge
description: Sub-skill that bridges E2E/unit test results and failure triage logs (logs/test_failures.jsonl, .build/last_test_failure_triage.json, test-results/results.json) into arch-graph-code-review-and-quality. Automatically runs arch-graph-init (build) if docs/architecture/graph.json is missing, or incremental sync if present.
---

# E2E Test Results -> Architecture Graph Code Review Bridge

## Overview
Triggered internally by `e2e-test-scaffold-and-autofix` after test execution or autofix edits. Ensures `docs/architecture/graph.json` is initialized or synced, injects test results and failure triage into `.build/review-context.json`, and hands off to `arch-graph-code-review-and-quality`.

## Workflow

1. **Check Architecture Graph Presence**:
   - If `docs/architecture/graph.json` does **not** exist: run `arch_graph.py build` (per `arch-graph-init`).
   - If `docs/architecture/graph.json` **exists**: run incremental `arch_graph.py sync`.

2. **Run Triage & Inject Test Results**:
   ```bash
   python "<e2e-skill-dir>/scripts/bootstrap_and_triage.py" --bridge-arch-review --repo .
   ```
   This executes `triage_review.py generate` + `triage_review.py package-context` and attaches `test_results_summary` (from `.build/last_test_failure_triage.json`, `logs/test_failures.jsonl`, and `test-results/results.json`) into `.build/review-context.json`.

3. **Invoke `arch-graph-code-review-and-quality`**:
   - Read `C:\Users\localasus2023\.gemini\config\plugins\arch-graph-suite\skills\arch-graph-code-review-and-quality\SKILL.md` (or `~/.gemini/config/plugins/arch-graph-suite/skills/arch-graph-code-review-and-quality/SKILL.md`).
   - Delegate the 5-axis review (`code-reviewer` subagent) over `docs/architecture/review-triage.md` and `.build/review-context.json` (including the attached `test_results_summary`), and pause at User Gate 3 for any optional refactors or orphan deletions.
