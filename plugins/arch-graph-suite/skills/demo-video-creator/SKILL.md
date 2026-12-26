---
name: demo-video-creator
description: >-
  Interactive demo video creator for CLI and Web applications. Relies on
  arch-graph-suite (docs/architecture/graph.json & ARCHITECTURE.md) for
  up-to-date repository file discovery and architectural scene planning,
  confirms scenes and custom Playwright steps with the user, captures real CLI
  logs or live browser execution, and records scrolling terminal or browser
  .webm demo videos. Compatible with Antigravity, Claude Code, Windsurf, and
  Cursor.
---

# Demo Video Creator

## Overview

`demo-video-creator` turns any **CLI application**, **Web application**, or **hybrid repository** into a polished, reproducible `.webm` demo video and screenshot set — without manual screen recording.

1. **Graph-Backed Scan**: Syncs (via checksum) or builds `docs/architecture/graph.json` using `arch-graph-suite` (`../arch-graph-planner/scripts/arch_graph.py`), then reads `graph.json` for the latest tracked files instead of running expensive full-repo scans or relying on stale `scan_report.json` data. When no Playwright specs cover the app, it reads `docs/architecture/ARCHITECTURE.md` and `FLOWS.md` to guide scene planning.
2. **Confirm**: Presents the scan summary and proposed scene list to the user, lets them choose `terminal`, `browser`, or `both`, edit/reorder scenes, set scroll-pause timing (default `3000ms`), and add extra Playwright steps before recording.
3. **Capture & Record**:
   - **CLI Mode**: Executes confirmed CLI commands via `scripts/demo_creator_client.py` to capture real stdout/exit codes/timings, then records a pure scrolling terminal application video using `assets/terminal_player.html` + `scripts/record_demo.mjs`.
   - **Browser Mode**: Launches/attaches to the web app URL, runs confirmed Playwright actions or existing specs, and records a `.webm` browser walkthrough.

## Dependencies

- **`arch-graph-suite`** (required):
  - `arch-graph-init` (`../arch-graph-init/SKILL.md`) — initializes `docs/architecture/graph.json`, `ARCHITECTURE.md`, and `FLOWS.md` if missing.
  - `arch-graph-planner` (`../arch-graph-planner/scripts/arch_graph.py`) — runs checksum-based incremental `sync` (or `build`) so `demo_creator_client.py` always reads the latest repository file list and fails loudly if the graph cannot be synced.
- `uv` (required to invoke `arch_graph.py` via `uv run --no-project`)
- `browser-testing-with-devtools` (optional, for live browser verification in IDEs with Chrome DevTools MCP)
- Python 3.10+ (stdlib only for `demo_creator_client.py` and `demo_creator_client.py`)
- Node.js 18+ and `playwright` (`npm install playwright`)

## Quick Start

```bash
# 1. Scan a local repo or GitHub URL (Python/Node/Go/Rust/JVM/OpenAPI/Electron/Monorepos)
python scripts/demo_creator_client.py --target /path/to/repo --output ./demo-out/scan_report.json

# 2. Capture real CLI logs (supports stdin, per-scene env, \r progress collapsing, secret redaction)
python scripts/demo_creator_client.py --scenes ./demo-out/scenes.json --cwd /path/to/repo --output ./demo-out/scenes_recorded.json

# 2b. Optional: Prepare uploaded product slides (.pptx, .pdf, .md, images)
python scripts/demo_creator_client.py --input /path/to/deck.pptx --output ./demo-out/slides.json

# 2c. Optional: Generate curl + Swagger UI scenes from an OpenAPI JSON spec
python scripts/demo_creator_client.py --openapi /path/to/openapi.json --base-url http://127.0.0.1:8000 --output-dir ./demo-out

# 3. Record terminal, browser, hybrid (--mode both), slides, spec, or electron for any screen preset
node scripts/record_demo.mjs --mode terminal --screen desktop-hd --slides ./demo-out/slides.json --slide-placement intro --scenes ./demo-out/scenes_recorded.json --captions --scroll-pause-ms 3000 --out-video ./demo-out/demo.webm
node scripts/record_demo.mjs --mode both --screen mobile-portrait --scenes ./demo-out/scenes_recorded.json --start-cmd "npm run dev -- --port 5173" --url http://localhost:5173 --steps ./demo-out/browser_steps.json --captions --out-video ./demo-out/mobile-demo.webm --export-mp4
node scripts/record_demo.mjs --mode spec --spec tests/e2e/smoke.spec.ts --out-video ./demo-out/spec-demo.webm
node scripts/record_demo.mjs --mode electron --electron-entry ./dist/main.js --steps ./demo-out/electron_steps.json --out-video ./demo-out/desktop-demo.webm
```

## Interactive Workflow

### Step 1: Sync Architecture Graph & Scan Target Repository
Ask the user for a **local directory path** or **GitHub URL**, then run:
```bash
uv run --no-project scripts/demo_creator_client.py --target "<path-or-github-url>" --output "./demo-out/scan_report.json"
```
`demo_creator_client.py` automatically runs `arch_graph.py sync` (when `docs/architecture/graph.json` exists) or `arch_graph.py build` (when missing), failing loudly if `arch-graph-suite` or `uv` is unavailable.

Read `./demo-out/scan_report.json` to inspect:
- `graph_action` & `tracked_files`: `"sync"` or `"build"` status and the up-to-date file list from `docs/architecture/graph.json`
- `architecture_context`: headings/flows from `docs/architecture/ARCHITECTURE.md` & `FLOWS.md` (used to propose scenes when `playwright_specs` is empty)
- `app_type`: `"cli"`, `"web"`, `"hybrid"`, or `"unknown"`
- `docs`: discovered `README.md` and `docs/*.md`
- `cli_entrypoints`: Python `[project.scripts]`, Node `bin`, etc.
- `web_scripts`: `package.json` `dev`/`preview` scripts
- `playwright_specs`: existing `*.spec.ts` / `*.spec.js` files

### Step 2: Live DOM Analysis (Web / Hybrid Apps)
Before finalizing Playwright steps for a web app, run live DOM analysis to discover fillable inputs, dropdowns, buttons, links, and initial runtime errors:
```bash
node scripts/analyze_dom.mjs --url http://localhost:5173 --start-cmd "npm run dev -- --port 5173" --output ./demo-out/dom_analysis.json
```

### Step 3: Confirm Scenes, Form Values & Ambiguities (Interactive Gate)
Before recording anything, present the scan + DOM analysis findings to the user and **ask for clarification** whenever:
- `ambiguities` contains `auth_gate_detected` (confirm guest login vs. test credentials).
- `ambiguities` contains `unlabeled_inputs` or `multiple_actions` (confirm which form fields to fill, what realistic sample values to enter, and which primary user flow to record).
- `discovered_routes` spans multiple pages (confirm which routes/tabs to include).

Confirm:
1. **Recording mode**: `terminal`, `browser`, `both`, `slides`, `spec`, or `electron`.
2. **Screen preset**: `desktop-hd`, `desktop-compact`, `square`, `mobile-portrait`, or custom `WxH`.
3. **Interactive Playwright steps**: Supports `goto`, `click`, `fill`, `select`, `check`, `uncheck`, `press`, `hover`, `waitForSelector`, `waitForText`, and `scroll`.
4. **Scroll pause & captions**: Default `3000ms` pause before each scroll step, plus `--captions`.

### Step 4: Capture Real Logs & Record Video + DOM Report
- For CLI scenes, run `scripts/demo_creator_client.py`.
- Run `scripts/record_demo.mjs` (automatically writes `<video>.dom_report.json` and `<video>.dom_report.md` in `browser` or `both` mode; pass `--strict-dom` to fail on any DOM/console/network error).

### Step 5: Parallel Sub-Agent Orchestration & Companion Skill Dispatch
`demo-video-creator` can spawn parallel sub-agents with individual bundled skills in `./skills/` to accelerate creation and remediate issues simultaneously:
- **Agent A (CLI Stream)**: Runs `demo_creator_client.py` + `demo_creator_client.py` for terminal & slide scenes.
- **Agent B (Live DOM & Browser)**: Runs `analyze_dom.mjs` + `record_demo.mjs` with automatic browser permissions (`--permissions`) and the bottom-right `aimiddleware.io/tools` text watermark.
- **Agent C (Issue Diagnosis / Polish)**: Triggered in parallel when code, docs, or `.dom_report.json` surface issues:

| Finding from Code / Docs / DOM Report | Bundled Skill to Trigger (Zero External Deps) |
|---|---|
| `consoleErrors`, `pageErrors`, `networkErrors` (>=400), or `stepErrors` > 0 | [`debugging-and-error-recovery`](./skills/debugging-and-error-recovery/SKILL.md) or [`browser-testing-with-devtools`](./skills/browser-testing-with-devtools/SKILL.md) |
| Unlabeled inputs, `horizontalOverflow: true`, or layout/accessibility gaps | [`frontend-ui-engineering`](./skills/frontend-ui-engineering/SKILL.md) |
| Slow route loads or heavy bundle/rendering bottlenecks | [`performance-optimization`](./skills/performance-optimization/SKILL.md) |
| Zero `playwright_specs` found in a web repository | [`test-driven-development`](./skills/test-driven-development/SKILL.md) |

## Windows & Native Desktop Notes

- **UTF-8 BOM Safety**: Windows PowerShell 5.1 `Set-Content -Encoding UTF8` prepends a `\uFEFF` BOM. `demo_creator_client.py`, `demo_creator_client.py`, `analyze_dom.mjs`, and `record_demo.mjs` strip UTF-8 BOMs automatically when loading JSON inputs; when authoring files directly in PowerShell, still prefer `[System.IO.File]::WriteAllText(..., [System.Text.UTF8Encoding]::new($false))`.
- **Long Simulation Timeouts**: Full physical/compiler CLI scenes frequently exceed the 60s default; pass `--timeout 180` (or higher) to `demo_creator_client.py` rather than cutting runs short.
- **Avoid Playwright Download Traps**: Never navigate a browser step (`goto` / `click`) directly to a route returning `Content-Disposition: attachment` during video capture (`page.goto: Download is starting` aborts recording). Serve an inline HTML preview route or convert downloadable artifacts to inline preview tabs first.
- **Native Windows Desktop Apps (Avalonia / WPF / WinUI)**: When the app is not browser- or Electron-hosted, use [`templates/capture_gui.ps1`](./templates/capture_gui.ps1) to bring the window to the foreground, switch tabs via UIAutomation, and capture `.png` frames into `--slides` for `record_demo.mjs`.
