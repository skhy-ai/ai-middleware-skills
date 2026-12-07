# `arch-graph-suite` — Self-Sustained Antigravity Plugin

A self-contained, token-efficient architecture graph, UML diagramming, planning, triage, and five-axis code review plugin. All 7 skills and the chaining rule (`rules/AGENTS.md`) live inside this single bundle—no external plugins required.

## Chained Workflow & User-Intervention Gates

```mermaid
flowchart LR
  S1["Stage 1: arch-graph-init"] --> G1{"User Gate 1: Approve Roots & Explorer"}
  G1 --> S2["Stage 2: arch-graph-planner -> planning-and-task-breakdown + documentation-and-adrs"]
  S2 --> G2{"User Gate 2: Approve Plan & Line Slices"}
  G2 --> S3["Stage 3: Targeted Slice Edits"]
  S3 --> S4["Stage 4: arch-graph-review -> arch-graph-code-review-and-quality -> code-review-and-quality"]
  S4 --> G3{"User Gate 3: Confirm Fixes & Orphan Deletions"}
```

## Bundled Contents

- **`rules/AGENTS.md`**: Always-on state machine chaining Stages 1 → 4 and enforcing User Gates 1–3.
- **`skills/arch-graph-init/`**: One-time polyglot `build` (`graph.json`, `ARCHITECTURE.md`, `FLOWS.md`, sleek white `explorer.html`).
- **`skills/arch-graph-planner/`**: Incremental hash `sync`, `summary`, `query`, `traverse`, `sequence`, `class-diagram`, `impact`, and bounded `read-segment` fallback.
- **`skills/arch-graph-code-review-and-quality/`**: Generates **What to Fix** vs. **What NOT to Fix** triage (`review-triage.md`, `review-triage.json`) and bounded `.build/review-context.json`.
- **`skills/arch-graph-review/`**: Post-edit incremental `sync` & orphan gate wrapper.
- **`skills/planning-and-task-breakdown/`**: Vertical task slicing (`tasks/plan.md`, `tasks/todo.md`).
- **`skills/documentation-and-adrs/`**: *Why*-comments, docstrings, and `docs/decisions/` ADRs.
- **`skills/code-review-and-quality/`**: Five-axis code review gate.

## Installation

### Windows (PowerShell)
```powershell
git clone https://github.com/skhy-ai/ai-middleware-skills.git
.\ai-middleware-skills\plugins\arch-graph-suite\install.ps1
# Optional: also install into Claude Code, Windsurf, and Cursor
.\ai-middleware-skills\plugins\arch-graph-suite\install.ps1 -AllIDEs
```

### macOS / Linux (Bash)
```bash
git clone https://github.com/skhy-ai/ai-middleware-skills.git
bash ./ai-middleware-skills/plugins/arch-graph-suite/install.sh
# Optional: also install into Claude Code, Windsurf, and Cursor
bash ./ai-middleware-skills/plugins/arch-graph-suite/install.sh --all-ides
```

### Verify Installation
```powershell
uv run --no-project "$HOME\.gemini\config\plugins\arch-graph-suite\skills\arch-graph-planner\scripts\arch_graph.py" --help
uv run --no-project "$HOME\.gemini\config\plugins\arch-graph-suite\skills\arch-graph-code-review-and-quality\scripts\triage_review.py" --help
```
