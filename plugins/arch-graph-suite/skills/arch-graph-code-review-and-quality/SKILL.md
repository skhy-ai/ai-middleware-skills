---
name: arch-graph-code-review-and-quality
license: AGPL-3.0
description: >-
  Generates post-graph review triage artifacts classifying What to Fix (cycles,
  oversized modules, untested hotspots, missing docstrings, orphan candidates)
  vs. What NOT to Fix (roots, ignored dirs, healthy unchanged modules), packages
  bounded slices for bundled code-review-and-quality, and pauses at User Gate 3.
---

# Architecture Graph Triage & Code Review (Stage 4)

## Overview

Bridges graph generation (`graph.json`) with **`code-review-and-quality`**. Instead of wasting tokens reading whole files during code review, it deterministically emits **What to Fix** vs. **What NOT to Fix** triage artifacts and hands bounded line-range slices directly to `code-review-and-quality`.

## Dependencies (Bundled Sibling Paths)

- **`arch-graph-planner`**: Sibling script `<skill_dir>/../arch-graph-planner/scripts/arch_graph.py` (`sync`, `read-segment`, `impact`).
- **`code-review-and-quality`**: Sibling skill `<skill_dir>/../code-review-and-quality/SKILL.md`.
- **`documentation-and-adrs`**: Sibling skill `<skill_dir>/../documentation-and-adrs/SKILL.md`.

## Quick Start

```powershell
uv run --no-project "<skill_dir>/scripts/triage_review.py" generate --graph docs/architecture/graph.json --repo . --output docs/architecture/review-triage.json --md-output docs/architecture/review-triage.md
uv run --no-project "<skill_dir>/scripts/triage_review.py" package-context --triage docs/architecture/review-triage.json --repo . --max-items 25 --max-slice-lines 120 --output .build/review-context.json
```

## Workflow

### 1. Incremental Sync Check
- If `docs/architecture/graph.json` does not exist, stop and run `arch-graph-init`.
- Otherwise run `uv run --no-project "<skill_dir>/../arch-graph-planner/scripts/arch_graph.py" sync --repo . --output docs/architecture/graph.json --arch-doc docs/architecture/ARCHITECTURE.md --flows-doc docs/architecture/FLOWS.md --html docs/architecture/explorer.html`.

### 2. Generate Fix vs. Do-Not-Fix Artifacts & Bounded Context
- Run `triage_review.py generate` (pass `--before .build/graph-before.json` when available) and `triage_review.py package-context`.

### 3. Pass Results to Bundled `code-review-and-quality`
Invoke a subagent (`invoke_subagent`, `TypeName: "code-reviewer"`, `Role: "Graph-Guided Code Reviewer"`) whose prompt **explicitly instructs** it to:
1. Read `<skill_dir>/../code-review-and-quality/SKILL.md` and `<skill_dir>/../documentation-and-adrs/SKILL.md`.
2. Review `docs/architecture/review-triage.md` and `.build/review-context.json` (using `<skill_dir>/../arch-graph-planner/scripts/arch_graph.py read-segment` only if an extra slice is needed).
3. Respect **What NOT to Fix** (`declared_roots`, `ignored_directories`, `dynamic_hooks` including `ui_handler`/`service_call`/`export`, `healthy_unchanged`).
4. Review `orphan_candidates` (which includes both `orphans.modules` and unreferenced `orphans.symbols`) and produce prioritized five-axis review findings (`Critical`, `Required`, `Nit`).

## Stage Transition & User Gate 3 (MANDATORY)

1. Present `docs/architecture/review-triage.md`, the `code-review-and-quality` findings, and any `orphan_candidates` (with `impact` counts).
2. **Pause and ask the user** before applying optional refactors or deleting any orphan modules/functions (or adding intentional ones to `.arch-graph-ignore.json`).

## Common Mistakes
- Running full `build` instead of incremental `sync` before triage.
- Reading raw `graph.json` or whole large files instead of `review-triage.md` + `.build/review-context.json`.
- Auto-deleting orphan candidates without explicit user confirmation.
