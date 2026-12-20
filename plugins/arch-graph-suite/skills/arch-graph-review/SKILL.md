---
name: arch-graph-review
license: AGPL-3.0
description: >-
  Post-edit architecture sync and quality review workflow. Runs incremental hash
  sync, delegates Fix vs. Do-Not-Fix triage artifact generation to
  arch-graph-code-review-and-quality, and enforces the orphan-code confirmation
  gate.
---

# Architecture Graph Sync, Review & Orphan Gate

## Overview

Runs after every code edit to keep `docs/architecture/` synchronized and chain directly into **`arch-graph-code-review-and-quality`** -> **`code-review-and-quality`**.

## Dependencies (Bundled Sibling Paths)

- **`arch-graph-planner`**: Sibling script `<skill_dir>/../arch-graph-planner/scripts/arch_graph.py`.
- **`arch-graph-code-review-and-quality`**: Sibling `<skill_dir>/../arch-graph-code-review-and-quality/SKILL.md` and `<skill_dir>/../arch-graph-code-review-and-quality/scripts/triage_review.py`.
- **`code-review-and-quality`**: Sibling `<skill_dir>/../code-review-and-quality/SKILL.md`.
- **`documentation-and-adrs`**: Sibling `<skill_dir>/../documentation-and-adrs/SKILL.md`.

## Workflow

1. **Incremental Sync**:
   ```powershell
   uv run --no-project "<skill_dir>/../arch-graph-planner/scripts/arch_graph.py" sync --repo . --output docs/architecture/graph.json --arch-doc docs/architecture/ARCHITECTURE.md --flows-doc docs/architecture/FLOWS.md --html docs/architecture/explorer.html
   ```
2. **Generate Fix vs. Do-Not-Fix Triage & Package Bounded Context**:
   Follow `<skill_dir>/../arch-graph-code-review-and-quality/SKILL.md` (`triage_review.py generate` + `package-context`). Triage surfaces both `orphans.modules` and `orphans.symbols` under `orphan_candidates`, while UI/IPC/API-wired handlers remain protected under `dynamic_hooks`.
3. **Hand Off to `code-review-and-quality` & Pause at User Gate 3**:
   This skill is the **sole owner** of the `code-reviewer` delegation (README §Modularity G6): `arch-graph-code-review-and-quality` only generates artifacts and `e2e-test-arch-review-bridge` only injects test results — neither delegates or gates. Delegate the 5-axis review via `invoke_subagent` on `.build/review-context.json`, then pause for explicit user confirmation before applying optional fixes or deleting any `orphan_candidates`.
