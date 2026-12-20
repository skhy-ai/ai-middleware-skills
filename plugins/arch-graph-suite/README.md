# `arch-graph-suite` — Self-Sustained Antigravity Plugin

A self-contained, token-efficient architecture graph, UML diagramming, planning, triage, five-axis code review, E2E test scaffolding/bridge, and demo video creator plugin. All **10 skills** and the chaining rule (`rules/AGENTS.md`) live inside this single bundle—no external plugins required.

## Chained Workflow & User-Intervention Gates

```mermaid
flowchart LR
  S1["Stage 1: arch-graph-init"] --> G1{"User Gate 1: Approve Roots & Explorer"}
  G1 --> S2["Stage 2: arch-graph-planner -> planning-and-task-breakdown + documentation-and-adrs"]
  G1 --> DVC["demo-video-creator (graph.json + ARCHITECTURE.md)"]
  S2 --> G2{"User Gate 2: Approve Plan & Line Slices"}
  G2 --> S3["Stage 3: Targeted Slice Edits (planned: arch-graph-implementation)"]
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

## Modularity & Guardrails — Planned Evolution (Not Yet Implemented)

> **Status: planned architecture, documentation only.** The modes, subcommands, and the one new skill below do **not** exist yet; current behavior remains the 10 skills above. This section is the contract future changes must satisfy before they land.

### Principle: extend an existing owner before creating a new skill

New functionality defaults to a **named mode** inside the skill that already owns the lifecycle stage, or to a **subcommand** in that skill's script. A new skill is admitted only if it passes all four tests: distinct **trigger**, distinct **artifact**, distinct **gate**, and distinct **owner** — and no existing skill can host it as a mode. (Stage 3, below, is currently the only gap that passes.)

### Guardrails (single-owner rules)

- **G1 — One owner per artifact:** `graph.json`/`ARCHITECTURE.md`/`FLOWS.md`/`explorer.html` → `arch_graph.py` (planner); `review-triage.*`/`.build/review-context.json` → `triage_review.py` (triage); `tasks/plan.md`/`tasks/todo.md` → `planning-and-task-breakdown`; ADRs/docstrings/changelog → `documentation-and-adrs`; `.arch-graph-ignore.json` schema → `arch-graph-init`.
- **G2 — One owner per gate:** Gate 1 = `arch-graph-init`, Gate 2 = `arch-graph-planner`, Gate 3 = `arch-graph-review`. The planned Stage 3 skill inherits Gate 2 approval and introduces **no new gate**.
- **G3 — Skills orchestrate, scripts compute.** Detection/classification heuristics live in exactly one script; skills reference sibling sections by path (e.g. `../documentation-and-adrs/SKILL.md §Bounded Symbol Documentation`) instead of copying instructions, which is how contradictory guidance drifts in.
- **G4 — Every mode declares its negative trigger:** e.g. planner *Explain mode* — use when intent is understanding; NOT when a change is intended (→ *Plan mode*, Gate 2). Modes are how capability grows without skill proliferation.
- **G5 — Stage naming:** `init (1) → planner (2) → implementation (3) → review/triage (4)`. Independent generics (`planning-and-task-breakdown`, `documentation-and-adrs`, `code-review-and-quality`, `e2e-test-scaffold-and-autofix`) stay graph-agnostic unless a mode explicitly says "if `graph.json` exists."
- **G6 — Delegation has one owner per handoff.** Only the lifecycle orchestrator of a stage invokes a subagent. Today the "invoke `code-reviewer`" instruction is duplicated in `arch-graph-review`, `arch-graph-code-review-and-quality`, and `e2e-test-arch-review-bridge` — this duplication is to be removed (review delegates; triage only generates artifacts; bridge only injects `test_results_summary`) before any new mode lands.

### Gap disposition: where each planned capability goes (no new skills, except Stage 3)

| Capability | Lands as | Owner |
|---|---|---|
| Stage 3 execution of approved slices | **New skill `arch-graph-implementation`** (thin orchestrator: approved-slice guard, `todo.md` check-off, per-slice sync-diff, handoff to Stage 4; explicitly NOT planning, doc style, test design, or review) | New (Stage 3) |
| Docstring backfill (`nodoc` burn-down) | Mode: `triage_review.py package-context --bucket missing_docstrings` selects/batches (≤25/run, fan-in priority); `documentation-and-adrs` gains a *Bounded Symbol Documentation* section defining writing rules; `arch-graph-init` Step 3 orchestrates | triage / documentation / init |
| Regression ratchet (`nodoc`/orphans/cycles must not increase) | Mode: `arch-graph-review --check` (exit code only, no subagent, no pause; for CI/pre-commit) over a new `arch_graph.py diff --before` subcommand; `--before` becomes mandatory so triage scopes to changed modules | review / planner script |
| Read-only "how does X work / impact of Y" | Mode: planner *Explain mode* (no `plan.md`, no Gate 2, no subagent delegation; reuses `query`/`traverse`/`sequence`/`impact`) | planner |
| Graph-guided focused-test selection | Mode in `e2e-test-scaffold-and-autofix` (only if `graph.json` exists) backed by an `arch_graph.py tests-for --target` subcommand | e2e scaffold / planner script |
| Refactor of oversized/cyclic modules | No new owner: triage diagnoses → planner slices extraction tasks (`planning-and-task-breakdown` gains refactor-slice guidance) → implementation executes → review verifies the graph delta | triage → planner → implementation |
| `.arch-graph-ignore.json` upkeep (`roots`, `ignore_dirs`, planned `doc_exempt` + baselines) | Section in `arch-graph-init` (*Maintaining `.arch-graph-ignore.json`*, re-invocable); `arch-graph-review` only references it at Gate 3 | init |
| Changelog/release notes from graph changes | Mode in `documentation-and-adrs` (its existing Changelog Maintenance section gains a graph-diff input) | documentation |

### `nodoc` lifecycle — one owner per step (planned)

Today `nodoc` is surfaced by the planner/explorer but owned by nobody: the detector flags every undocumented public symbol, `documentation-and-adrs` says not to document self-evident code, and triage ranks docs last — so the backlog (e.g. 69–93% of public symbols in `ai-middleware-core` / `ai-middleware-desktop-ui` committed graphs) is re-reported every run and grows with each edit. The planned ownership:

| Step | Owner | Planned action |
|---|---|---|
| Classify | `arch_graph.py` (single source) | Emit per-symbol `doc_tier`/`doc_exempt_reason` into `graph.json` (Tier 1 exported API = must document; Tier 2 internal = brief *why*; Tier 3 trivial/typed/`__init__`/test = exempt). `summary`, triage, and `explorer.html` consume this instead of recomputing the predicate (currently triplicated). |
| Baseline | `arch-graph-init` | Record baseline `nodoc` counts + `doc_exempt` patterns in `.arch-graph-ignore.json`; Gate 1 sign-off includes the baseline. |
| Plan | `arch-graph-planner` | Generate doc tasks only for *touched* slices (Boy-Scout rule). |
| Write | `arch-graph-implementation` → `documentation-and-adrs` rules | New/changed public API documented per tier; implementation references the doc skill, never restates it. |
| Ratchet | `arch-graph-review --check` | Fail only on *new* `nodoc` vs `.build/graph-before.json`; absolute backlog is baselined, not blocking. |

### Implementation order

1. **Dedup pass (no new skills):** single-source `doc_tier` in `arch_graph.py`; remove duplicated `code-reviewer` delegation from triage/bridge; reconcile tiers in `documentation-and-adrs` (resolves the "don't document obvious code" contradiction).
2. **Modes + subcommands:** planner Explain mode; review `--check` mode + `arch_graph.py diff`; init ignore-maintenance + backfill orchestration; e2e graph-guided selection + `tests-for`.
3. **One new skill:** `arch-graph-implementation`, registered in `skills.json`, `plugin.json` suggested prompts, the matrix above, and `rules/AGENTS.md` (suite becomes 11 skills).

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
