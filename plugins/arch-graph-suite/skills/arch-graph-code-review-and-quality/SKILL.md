---
name: arch-graph-code-review-and-quality
license: AGPL-3.0
description: >-
  Generates post-graph review triage artifacts classifying What to Fix (cycles,
  oversized modules, untested hotspots, missing docstrings, orphan candidates)
  vs. What NOT to Fix (roots, ignored dirs, healthy unchanged modules), packages
  bounded slices, and hands off to arch-graph-review (sole owner of User Gate 3).
---

# Architecture Graph Triage & Code Review (Stage 4)

## Overview

Bridges graph generation (`graph.json`) with **`code-review-and-quality`** (via `arch-graph-review`). Instead of wasting tokens reading whole files during code review, it deterministically emits **What to Fix** vs. **What NOT to Fix** triage artifacts and bounded line-range slices, then hands off — it never delegates, edits, or gates by itself (README §Modularity G6).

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

### 3. Hand Off Artifacts to `arch-graph-review` (Do NOT Delegate Here)
This skill **only generates artifacts** (`review-triage.md`/`.json`, `.build/review-context.json`); it never invokes subagents, edits code, or pauses at a gate. Return the artifacts to **`arch-graph-review`**, the single owner of the `code-review-and-quality` delegation and User Gate 3 (README §Modularity G6) — the reviewer there respects **What NOT to Fix** and reviews `orphan_candidates`. Callers such as `e2e-test-arch-review-bridge` likewise hand off to `arch-graph-review` instead of delegating themselves.

## Stage Transition (No Gate Here)

1. Hand `docs/architecture/review-triage.md`, `docs/architecture/review-triage.json`, and `.build/review-context.json` to **`arch-graph-review`** (or the caller that invoked this skill).
2. `arch-graph-review` alone delegates to `code-review-and-quality`, presents findings + `orphan_candidates` (with `impact` counts), and pauses at **User Gate 3** before any optional refactor or deletion.

## Common Mistakes
- Running full `build` instead of incremental `sync` before triage.
- Reading raw `graph.json` or whole large files instead of `review-triage.md` + `.build/review-context.json`.
- Auto-deleting orphan candidates without explicit user confirmation.
- Invoking the `code-reviewer` subagent from this skill (delegation is owned solely by `arch-graph-review`, G6) or recomputing doc gaps locally instead of consuming `doc_tier`/`doc_status` from `graph.json`.
