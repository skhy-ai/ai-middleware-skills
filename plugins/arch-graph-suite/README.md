# `arch-graph-suite` — Self-Sustained Antigravity Plugin

A self-contained, token-efficient architecture graph, UML diagramming, planning, triage, five-axis code review, E2E test scaffolding/bridge, and demo video creator plugin. All **10 skills** and the chaining rule (`rules/AGENTS.md`) live inside this single bundle—no external plugins required.

## Chained Workflow & User-Intervention Gates

```mermaid
flowchart LR
  S1["Stage 1: arch-graph-init"] --> G1{"User Gate 1: Approve Roots & Explorer"}
  G1 --> S2["Stage 2: arch-graph-planner -> planning-and-task-breakdown + documentation-and-adrs"]
  G1 --> DVC["demo-video-creator (graph.json + ARCHITECTURE.md)"]
  S2 --> G2{"User Gate 2: Approve Plan & Line Slices"}
  G2 --> S3["Stage 3: Targeted Slice Edits"]
  S3 --> S4["Stage 4: arch-graph-review -> arch-graph-code-review-and-quality -> code-review-and-quality"]
  S4 --> G3{"User Gate 3: Confirm Fixes & Orphan Deletions"}
  E2E["e2e-test-scaffold-and-autofix"] -. "optional --bridge-arch-review" .-> BR["e2e-test-arch-review-bridge"]
  BR --> S4
```

## Skill Connections: Independent vs. Dependent

Not every skill in this suite requires the architecture graph. Use the matrix below to see which skills can be invoked **independently** and which **depend** on other skills in the suite:

| Skill | Mode | Depends On | Connects To / Triggers | Purpose |
|---|---|---|---|---|
| **`planning-and-task-breakdown`** | **Independent** | None (works standalone) | Consumed by `arch-graph-planner` | Vertical task slicing (`tasks/plan.md`, `tasks/todo.md`). |
| **`documentation-and-adrs`** | **Independent** | None (works standalone) | Consumed by `arch-graph-init`, `arch-graph-planner`, `arch-graph-review` | *Why*-comments, docstrings, and `docs/decisions/` ADRs. |
| **`code-review-and-quality`** | **Independent** | None (works standalone) | Consumed by `arch-graph-code-review-and-quality` | Five-axis code review gate (correctness, readability, architecture, security, performance). |
| **`e2e-test-scaffold-and-autofix`** | **Independent** (with optional bridge) | None for discovery/scaffold/autofix; optional `arch-graph-suite` for `--bridge-arch-review` | Triggers `e2e-test-arch-review-bridge` on failure or `--always-review` | Cross-OS E2E test scaffolding (`pytest`, Playwright), dependency bootstrap, structured failure logging, and autofix. |
| **`arch-graph-init`** | **Dependent** | `arch-graph-planner` (`arch_graph.py`), `documentation-and-adrs` | Hands off to `arch-graph-planner` (User Gate 1) | One-time polyglot `build` (`graph.json`, `ARCHITECTURE.md`, `FLOWS.md`, `explorer.html`). |
| **`arch-graph-planner`** | **Dependent** | `docs/architecture/graph.json` (via `arch-graph-init`), `planning-and-task-breakdown`, `documentation-and-adrs` | Feeds Stage 3 edits and `arch-graph-review` (User Gate 2) | Incremental hash `sync`, `summary`, `query`, `traverse`, `sequence`, `class-diagram`, `impact`, and bounded `read-segment`. |
| **`arch-graph-code-review-and-quality`** | **Dependent** | `arch-graph-planner` (`graph.json`), `code-review-and-quality` | Invoked by `arch-graph-review` & `e2e-test-arch-review-bridge` | Generates **What to Fix** vs. **What NOT to Fix** triage (`review-triage.md`, `review-triage.json`) and `.build/review-context.json`. |
| **`arch-graph-review`** | **Dependent** | `arch-graph-planner` (`sync`), `arch-graph-code-review-and-quality`, `documentation-and-adrs` | Pauses at User Gate 3 for fixes & orphan deletions | Post-edit incremental `sync` & orphan confirmation gate wrapper. |
| **`e2e-test-arch-review-bridge`** | **Dependent** | `e2e-test-scaffold-and-autofix`, `arch-graph-init` / `arch-graph-planner`, `arch-graph-code-review-and-quality` | Injects `test_results_summary` into `.build/review-context.json` | Bridges E2E/unit test results and failure logs into `arch-graph-code-review-and-quality`. |
| **`demo-video-creator`** | **Dependent** | `arch-graph-init` / `arch-graph-planner` (`graph.json` & `ARCHITECTURE.md`), `uv` | Optionally invokes `browser-testing-with-devtools` & remediation skills | Graph-backed CLI, Electron, and Web `.webm` demo video creator (uses `graph.json` to avoid stale/expensive scans). |

## Does This Require an MCP Server?

**No.** Currently, `arch-graph-suite` does **not** require an MCP server to download or run:
- All skills, rules, and scripts (`arch_graph.py`, `triage_review.py`, `bootstrap_and_triage.py`, `scan_repo.py`, etc.) run **100% locally** via `uv` and Node.js.
- The only optional MCP integration is `chrome-devtools-mcp` (used interactively by `demo-video-creator` and `e2e-test-scaffold-and-autofix` when live browser inspection is enabled).

## Hosting & IP Protection Strategy (Remote MCP + Thin Client)

Because local `SKILL.md` files and Python/Node scripts distributed via GitHub expose source code, commercial/proprietary distribution should separate the **thin client** from the **proprietary engine**:

1. **Thin Local Plugin (`ai-middleware-landing-page` downloads / `skills.json`)**:
   - Users download only lightweight `SKILL.md` prompts and a thin CLI/MCP client config (no proprietary graph/triage/video source code on disk).
   - **`ai-middleware-landing-page`** (`aimiddleware.io`) is the right place for **documentation, user auth, API key management, billing, and thin plugin downloads** (`public/downloads/`), rather than running heavy graph/Playwright workloads inside static/edge functions.
2. **Dedicated Remote MCP Server (`mcp.aimiddleware.io`)**:
   - Host the proprietary indexing, triage, and rendering engine on a dedicated container/VM backend (e.g., Cloud Run, Fly.io, Railway, or VPS) exposing a **Streamable HTTP MCP** endpoint authenticated via Bearer API key.
   - Local thin clients send only scoped file hashes/ASTs or workspace snapshots over HTTPS, keeping core algorithms and heuristics protected server-side.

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
uv run --no-project "$HOME\.gemini\config\plugins\arch-graph-suite\skills\demo-video-creator\scripts\scan_repo.py" --help
uv run --no-project "$HOME\.gemini\config\plugins\arch-graph-suite\skills\e2e-test-scaffold-and-autofix\scripts\bootstrap_and_triage.py" --help
```
