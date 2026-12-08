---
name: arch-graph-init
license: AGPL-3.0
description: >-
  One-time repository initialization for graph-first architecture workflows.
  Runs the initial polyglot graph build (graph.json, ARCHITECTURE.md, FLOWS.md,
  explorer.html), configures .arch-graph-ignore.json roots, audits missing
  docstrings using bounded line slices, and pauses at User Gate 1 for sign-off
  before handing off to arch-graph-planner.
---

# Architecture Graph Initialization (Stage 1)

## Overview

Runs **once per repository** (when `docs/architecture/graph.json` does not exist yet, or when the user explicitly requests a full re-index). Establishes the baseline polyglot graph, UML diagrams, root exclusions, and docstrings so downstream stages only run fast incremental `sync`.

## Dependencies (Bundled Sibling Paths)

- **`arch-graph-planner`**: Sibling script `<skill_dir>/../arch-graph-planner/scripts/arch_graph.py`.
- **`documentation-and-adrs`**: Sibling skill `<skill_dir>/../documentation-and-adrs/SKILL.md`.

## Workflow

### 1. Run One-Time Full Build

```powershell
uv run --no-project "<skill_dir>/../arch-graph-planner/scripts/arch_graph.py" build --repo . --output docs/architecture/graph.json --arch-doc docs/architecture/ARCHITECTURE.md --flows-doc docs/architecture/FLOWS.md --html docs/architecture/explorer.html
```

### 2. Review Summary & Configure Roots

```powershell
uv run --no-project "<skill_dir>/../arch-graph-planner/scripts/arch_graph.py" summary --graph docs/architecture/graph.json
```

- Inspect `orphans` output (modules and symbols) and `## External APIs & Background Services` in `ARCHITECTURE.md`. UI/JSX handlers, Electron IPC (`ipcMain`/`ipcRenderer`), and HTTP API calls (`apiClient.*`, `fetch`) are automatically detected so wired handlers are not flagged as orphans. If intentional CLI scripts, vendored folders (`ignore_dirs`), or entrypoints are flagged, record them in `.arch-graph-ignore.json` (`{"ignore_dirs": [...], "roots": [...]}`) and run `sync` once.

### 3. Baseline Docstring & Comment Pass (Bounded Line Slices Only)

> [!IMPORTANT]
> Never read full large source files or raw `graph.json`. Use `read-segment` (by `--symbol` or `--file --start --end --max-lines 150`) to inspect only symbols missing docstrings.

## Stage Transition & User Gate 1 (MANDATORY)

Before advancing to **`arch-graph-planner`** (Stage 2):
1. Present `docs/architecture/ARCHITECTURE.md`, `docs/architecture/FLOWS.md`, and offer to serve `docs/architecture/explorer.html`:
   ```powershell
   uv run --no-project "<skill_dir>/../arch-graph-planner/scripts/arch_graph.py" serve --dir docs/architecture --port 8765
   ```
2. **Pause and ask the user** to confirm `.arch-graph-ignore.json` roots/ignores and sign off on the baseline architecture before planning any changes.
