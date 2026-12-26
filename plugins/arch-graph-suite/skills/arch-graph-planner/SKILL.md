---
name: arch-graph-planner
license: AGPL-3.0
description: >-
  Token-efficient, graph-first planning workflow (Stage 2). Uses incremental
  hash sync (never full rebuilds when graph.json exists), queries exact method
  line ranges and UML sequence/class diagrams, provides a bounded read-segment
  fallback, delegates to bundled planning-and-task-breakdown and
  documentation-and-adrs via subagent, and pauses at User Gate 2 before edits.
---

# Architecture Graph-First Planner (Stage 2)

## Overview

Saves tokens by querying `docs/architecture/` rather than scanning or reading whole source files. Every symbol/method node carries exact `start_line..end_line` coordinates, and a bounded `read-segment` fallback handles unindexed files cleanly.

### Polyglot, UI/IPC & External Service Coverage
- Extracts React/TS typed arrow components & handlers, JSX component/event wiring (`<Comp`, `onClick`, `addEventListener`), `export default` / named exports, Electron IPC (`ipcMain`/`ipcRenderer`), and external HTTP API calls (`apiClient.*`, `fetch`) so wired handlers are not flagged as false-positive orphans.
- `ARCHITECTURE.md` includes `## External APIs & Background Services`, `FLOWS.md` includes API/IPC-driven Mermaid sequence diagrams, and `explorer.html` dynamically generates per-file Sequence Flows (including external API/IPC calls) when clicking any file on the left sidebar.

## Dependencies (Bundled Sibling Paths)

- **`arch-graph-init`** (Stage 1): Sibling `<skill_dir>/../arch-graph-init/SKILL.md` — run first **only** if `docs/architecture/graph.json` does not exist.
- **`planning-and-task-breakdown`**: Sibling `<skill_dir>/../planning-and-task-breakdown/SKILL.md`.
- **`documentation-and-adrs`**: Sibling `<skill_dir>/../documentation-and-adrs/SKILL.md`.
- **`arch-graph-code-review-and-quality`** (Stage 4): Sibling `<skill_dir>/../arch-graph-code-review-and-quality/SKILL.md`.

## Strict Token-Saving Rules

> [!IMPORTANT]
> 1. **Never re-run `build` when `graph.json` exists.** Always run `sync` (exits immediately with `reindexed: 0` if clean, or re-parses only modified files).
> 2. **Never `read_file` raw `docs/architecture/graph.json`** or full source files over ~150 lines. Use `summary`, `ARCHITECTURE.md`, `FLOWS.md`, `query`, `search`, `traverse`, `sequence`, and `read-segment`.

## Workflow

### 1. Incremental Sync & Compact Digest

```powershell
uv run --no-project "<skill_dir>/scripts/arch_graph_client.py" sync --repo . --output docs/architecture/graph.json --arch-doc docs/architecture/ARCHITECTURE.md --flows-doc docs/architecture/FLOWS.md --html docs/architecture/explorer.html
uv run --no-project "<skill_dir>/scripts/arch_graph_client.py" summary --graph docs/architecture/graph.json
```

### 2. Query Exact Method Line Ranges, Sequence Flows & Traversal

- **Search & Query exact `start_line..end_line`**:
  ```powershell
  uv run --no-project "<skill_dir>/scripts/arch_graph_client.py" search --graph docs/architecture/graph.json --query "<term>"
  uv run --no-project "<skill_dir>/scripts/arch_graph_client.py" query --graph docs/architecture/graph.json --symbol "<name>"
  ```
- **Read ONLY the target method/segment (or direct fallback)**:
  ```powershell
  uv run --no-project "<skill_dir>/scripts/arch_graph_client.py" read-segment --repo . --graph docs/architecture/graph.json --symbol "<Class.method>" --context 2 --max-lines 150
  uv run --no-project "<skill_dir>/scripts/arch_graph_client.py" read-segment --repo . --file "<relpath>" --start <N> --end <M> --max-lines 150
  ```
- **Traverse or Generate UML Sequence / Class Views on User Feedback**:
  ```powershell
  uv run --no-project "<skill_dir>/scripts/arch_graph_client.py" traverse --graph docs/architecture/graph.json --node "<module_or_symbol>" --depth 2 --direction both --format mermaid
  uv run --no-project "<skill_dir>/scripts/arch_graph_client.py" sequence --graph docs/architecture/graph.json --entry "<entrypoint_or_symbol>" --depth 3 --format mermaid
  uv run --no-project "<skill_dir>/scripts/arch_graph_client.py" class-diagram --graph docs/architecture/graph.json --node "<module>"
  uv run --no-project "<skill_dir>/scripts/arch_graph_client.py" impact --graph docs/architecture/graph.json --target "<module_or_symbol>"
  ```

### 3. Trigger `planning-and-task-breakdown` & `documentation-and-adrs` Internally

Invoke a subagent (`invoke_subagent`, `TypeName: "self"`, `Role: "Architecture Task Planner"`) whose prompt **explicitly instructs** it to:
1. Read `<skill_dir>/../planning-and-task-breakdown/SKILL.md` and `<skill_dir>/../documentation-and-adrs/SKILL.md`.
2. Consume **only** `summary` / `ARCHITECTURE.md` / `FLOWS.md` plus the exact `file:start_line-end_line` slices from `query` / `read-segment`.
3. Save a vertically sliced plan to `tasks/plan.md` and `tasks/todo.md` (recording exact `file:start-end` slices per task), plus an ADR in `docs/decisions/` if architectural boundaries change.
4. Save `.build/graph-before.json` (`copy docs/architecture/graph.json .build/graph-before.json`) for post-edit diffing.

## Stage Transition & User Gate 2 (MANDATORY)

Before proceeding to **Stage 3 (Code Edits)** and **Stage 4 (`arch-graph-review` -> `arch-graph-code-review-and-quality`)**:
1. Present `tasks/plan.md`, `tasks/todo.md`, and the `impact` / `sequence` slice to the user.
2. **Pause and wait for explicit user approval** before editing source code.
3. After edits finish, **automatically trigger `arch-graph-review` / `arch-graph-code-review-and-quality`**.
