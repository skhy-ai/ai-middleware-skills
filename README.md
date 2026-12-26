# AI Middleware Skills (`skhy-ai/ai-middleware-skills`)

Official agentic skills repository for **AI Middleware** (`aimiddleware`), **Architecture Graph & E2E Suite** (`arch-graph-suite`), **Scientific & Aerospace Suite** (`scientific-suite`), **Multi-Repo Release Distribution**, and **Demo Video Creator** workflows (**34 skills** in `skills.json`).

## Install Any Skill via AI Middleware CLI

```bash
aimiddleware skills install <skill-name>
```

For example:

```bash
aimiddleware skills install arch-graph-init
aimiddleware skills install demo-video-creator
aimiddleware skills install aimiddleware-setup-and-tiers
aimiddleware skills install scientific-drug-discovery
```

You can also browse all available tools and copy install commands on the AI Middleware Landing Page (`/tools`).

## Running Skills Locally with the AI Middleware CLI

All proprietary execution engines now live inside the compiled **AI Middleware (`vidur`)** binary (`23` engines, `66` MCP tools). The open-source skills in this repo contain only `SKILL.md`, JSON schemas, unit tests, and thin `*_client.py` shims that talk locally to `aimiddleware` / `vidur`.

### 1. Check Local Daemons & Available Engines

```bash
# Confirm local daemons are running (vidur:8000+, datas:8001+, datac:8002+, orchestrator:8003+)
aimiddleware status --json

# List compiled skill engines hosted by Vidur and their actions/entitlements
aimiddleware skills engines --json

# List tactical domain skill clusters
aimiddleware skills domains --json
```

> If port `8000` is occupied, `daemon_manager.py` automatically shifts the 4-port series (`8010`–`8013`) and records the active ports in `.aimiddleware_daemons.json`. Both `aimiddleware` and the thin client shims auto-discover the active port.

### 2. Execute Any Compiled Skill Engine (`aimiddleware skills exec`)

```bash
# General form
aimiddleware skills exec <skill-slug> --action <action> [--args-json '<json>'] [--repo <path>] [--json]

# Examples
aimiddleware skills exec llm-eval-probe-architect --action scaffold --args-json '{"name":"my-eval","modes":["text","vision","multi-turn","judge"]}' --json
aimiddleware skills exec arch-graph-planner --action sync --repo . --json
aimiddleware skills exec scientific-orbital-mechanics --action hohmann --args-json '{"r1_km":6778,"r2_km":7000}' --json
aimiddleware skills exec ai-search-seo-geo --action audit --repo . --json
aimiddleware skills exec repo-history-sanitizer --action audit --repo . --json
```

> `repo-history-sanitizer` also keeps its standalone open-source `scripts/repo_sanitize.py` utility for offline git-history hygiene.
> For gated/pro tier engines, unlock the local Quantum Vault first with `aimiddleware vault unlock`.

### 3. Call via Thin Client Shims (Python)

Every migrated skill includes a lightweight `scripts/*_client.py` shim that wraps `skills/_shared/vidur_client.py`. It probes local `vidur` HTTP (`/health` → `POST /api/v2/skills/<slug>/run`) and falls back to `aimiddleware skills exec <slug> --json`:

```bash
# Shared thin client
python skills/_shared/vidur_client.py llm-eval-probe-architect --action scaffold

# Per-skill named shim
python skills/scientific-orbital-mechanics/scripts/orbit_client.py hohmann --r1-km 6778 --r2-km 7000
python plugins/arch-graph-suite/skills/arch-graph-planner/scripts/arch_graph_client.py sync --repo .
```

### 4. Use with Claude Code, OpenCode, Cursor & Windsurf (Local `stdio` MCP)

Expose all compiled Vidur skill engines as native MCP tools using `aimiddleware mcp serve`:

- **Claude Code** (`.mcp.json`):
  ```json
  {
    "mcpServers": {
      "aimiddleware-vidur": {
        "command": "aimiddleware",
        "args": ["mcp", "serve"]
      }
    }
  }
  ```
- **OpenCode** (`opencode.json`):
  ```json
  {
    "mcp": {
      "aimiddleware-vidur": {
        "type": "local",
        "command": ["aimiddleware", "mcp", "serve"]
      }
    }
  }
  ```

You can also inspect the same tool list over local HTTP at `http://127.0.0.1:<vidur_port>/api/v2/mcp/skills-tools` or from the **Built-In Vidur Skill Tools** tab in **AI Middleware Desktop UI → MCP Gateway**.

### 5. Attach Skills to AI Middleware Hub Chat Sessions

```bash
aimiddleware skills attach arch-graph-planner
aimiddleware skills detach arch-graph-planner
```

## Skill Groups: Independent vs. Dependent

Skills in this repository fall into **4 groups**:

```mermaid
flowchart LR
  subgraph G1["1. Standalone Engineering & Web/Security/Scientific (Independent)"]
    IND["Web & Growth / Security & Ops / AI & Eval / Docs & Pitch / Scientific"]
  end
  subgraph G2["2. AI Middleware CLI Ops (Requires aimiddleware CLI)"]
    CLI["setup-and-tiers / network-firewall / vault-and-keys / recipes-and-data / hub-chat-mcp"]
  end
  subgraph G3["3. arch-graph-suite (10 Bundled Skills)"]
    CORE["planning-and-task-breakdown / documentation-and-adrs / code-review-and-quality (Independent)"]
    GRAPH["arch-graph-init -> arch-graph-planner -> arch-graph-review -> arch-graph-code-review-and-quality"]
    E2E["e2e-test-scaffold-and-autofix (Independent) -.-> e2e-test-arch-review-bridge -> arch-graph-code-review-and-quality"]
    DVC["demo-video-creator -> arch-graph-init / arch-graph-planner"]
  end
  subgraph G4["4. Release & Scientific Chained Suites"]
    REL["cross-platform-installer + electron-desktop-ship + repo-history-sanitizer -> multi-repo-release-distribution"]
    SCI["scientific-suite (9 Chained Skills): orbital + cfd + signal + fusion + geospatial + cad + decision-brief + drug + deep-research"]
  end
```

### Complete Skill Inventory & Dependency Matrix

#### A. Standalone Engineering, Web, Security, Eval, Docs & Scientific Skills (**Independent**)
These skills have **no cross-skill dependencies** and can be installed and run independently on any repository:

| Skill | Category | Mode | External / Runtime Requirements | Install Command |
|---|---|---|---|---|
| `cross-platform-installer` | CLI & Ops | **Independent** | Python / OS packagers (`makensis`, `pkgbuild`, `dpkg`) | `aimiddleware skills install cross-platform-installer` |
| `repo-history-sanitizer` | CLI & Ops | **Independent** | `git`, Python 3.10+ | `aimiddleware skills install repo-history-sanitizer` |
| `electron-desktop-ship` | CLI & Ops | **Independent** | Node.js, Electron, Playwright (optional) | `aimiddleware skills install electron-desktop-ship` |
| `ai-search-seo-geo` | Web & Growth | **Independent** | Python 3.10+ | `aimiddleware skills install ai-search-seo-geo` |
| `i18n-theme-parity` | Web & Growth | **Independent** | Python 3.10+ | `aimiddleware skills install i18n-theme-parity` |
| `commerce-marketplace-checkout` | Web & Growth | **Independent** | None (code/audit skill) | `aimiddleware skills install commerce-marketplace-checkout` |
| `cloud-security-posture-audit` | Security & Ops | **Independent** | Python 3.10+ | `aimiddleware skills install cloud-security-posture-audit` |
| `supabase-auth-email-migration` | Security & Ops | **Independent** | Python 3.10+ | `aimiddleware skills install supabase-auth-email-migration` |
| `llm-eval-probe-architect` | AI & Eval | **Independent** | Python 3.10+ | `aimiddleware skills install llm-eval-probe-architect` |
| `ai-provider-gateway-routing` | AI & Eval | **Independent** | Python 3.10+ | `aimiddleware skills install ai-provider-gateway-routing` |
| `repo-to-whitepaper-pitch` | Docs & Pitch | **Independent** | None (HTML/CSS/Mermaid generation) | `aimiddleware skills install repo-to-whitepaper-pitch` |
| `constraint-gated-decision-brief` | Docs & Pitch | **Independent** | Python 3.10+ (pairs with `repo-to-whitepaper-pitch`) | `aimiddleware skills install constraint-gated-decision-brief` |
| `docs-hub-and-pdf-viewer` | Docs & Pitch | **Independent** | Python 3.10+ | `aimiddleware skills install docs-hub-and-pdf-viewer` |
| `geospatial-3d-simulator` | Scientific & Domain | **Independent** | Python 3.10+ (Leaflet / Three.js) | `aimiddleware skills install geospatial-3d-simulator` |
| `parametric-3d-cad-workbench` | Scientific & Domain | **Independent** | Python 3.10+ (offline Three.js / STL) | `aimiddleware skills install parametric-3d-cad-workbench` |
| `scientific-drug-discovery` | Scientific & Domain | **Independent** | Python 3.10+ (RDKit optional) | `aimiddleware skills install scientific-drug-discovery` |
| `scientific-deep-research` | Scientific & Domain | **Independent** | None (literature synthesis workflow) | `aimiddleware skills install scientific-deep-research` |
| `scientific-orbital-mechanics` | Scientific & Domain | **Independent** | Python 3.10+ (Hohmann & VLEO/ABEP closure) | `aimiddleware skills install scientific-orbital-mechanics` |
| `scientific-aerodynamics-cfd` | Scientific & Domain | **Independent** | Python 3.10+ (Mach, Knudsen, SU2/OpenFOAM) | `aimiddleware skills install scientific-aerodynamics-cfd` |
| `scientific-signal-and-telemetry` | Science & Research | **Independent** | Python 3.10+ (Hann FFT, Nyquist, SI units) | `aimiddleware skills install scientific-signal-and-telemetry` |
| `spatial-sensor-fusion` | Scientific & Domain | **Independent** | Python 3.10+ (Kalman/SAPIENT + Space-ROS TF) | `aimiddleware skills install spatial-sensor-fusion` |
| `multi-repo-release-distribution` | CLI & Ops | **Chained** | `gh`, `git-lfs`, delegates to `cross-platform-installer`, `electron-desktop-ship`, `repo-history-sanitizer` | `aimiddleware skills install multi-repo-release-distribution` |

#### B. AI Middleware CLI Ops (**Dependent on `aimiddleware` CLI**)
These skills can be used **independently of each other**, but require the **`aimiddleware`** CLI/runtime installed locally:

| Skill | Category | Mode | Depends On | Install Command |
|---|---|---|---|---|
| `aimiddleware-setup-and-tiers` | CLI & Ops | **Dependent (CLI)** | `aimiddleware` CLI | `aimiddleware skills install aimiddleware-setup-and-tiers` |
| `aimiddleware-network-firewall` | CLI & Ops | **Dependent (CLI)** | `aimiddleware` CLI | `aimiddleware skills install aimiddleware-network-firewall` |
| `aimiddleware-vault-and-keys` | CLI & Ops | **Dependent (CLI)** | `aimiddleware` CLI | `aimiddleware skills install aimiddleware-vault-and-keys` |
| `aimiddleware-recipes-and-data` | CLI & Ops | **Dependent (CLI)** | `aimiddleware` CLI | `aimiddleware skills install aimiddleware-recipes-and-data` |
| `aimiddleware-hub-chat-mcp` | CLI & Ops | **Dependent (CLI)** | `aimiddleware` CLI (manages MCP servers) | `aimiddleware skills install aimiddleware-hub-chat-mcp` |

#### C. `arch-graph-suite` Plugin Bundle (**10 Skills — Mixed Independent & Chained**)
`plugins/arch-graph-suite/` bundles 10 skills plus `rules/AGENTS.md`. See [plugins/arch-graph-suite/README.md](plugins/arch-graph-suite/README.md) for the full dependency matrix and stage gates:

| Skill | Mode | Depends On | Install / Path |
|---|---|---|---|
| `planning-and-task-breakdown` | **Independent** | None | Bundled in `plugins/arch-graph-suite/` |
| `documentation-and-adrs` | **Independent** | None | Bundled in `plugins/arch-graph-suite/` |
| `code-review-and-quality` | **Independent** | None | Bundled in `plugins/arch-graph-suite/` |
| `e2e-test-scaffold-and-autofix` | **Independent** (optional bridge) | None for E2E; optional `arch-graph-suite` for `--bridge-arch-review` | `aimiddleware skills install e2e-test-scaffold-and-autofix` |
| `arch-graph-init` | **Dependent** | `arch-graph-planner` (`arch_graph_client.py`), `documentation-and-adrs` | `aimiddleware skills install arch-graph-init` |
| `arch-graph-planner` | **Dependent** | `arch-graph-init` (`graph.json`), `planning-and-task-breakdown`, `documentation-and-adrs` | `aimiddleware skills install arch-graph-planner` |
| `arch-graph-code-review-and-quality` | **Dependent** | `arch-graph-planner` (`graph.json`), `code-review-and-quality` | `aimiddleware skills install arch-graph-code-review-and-quality` |
| `arch-graph-review` | **Dependent** | `arch-graph-planner` (`sync`), `arch-graph-code-review-and-quality`, `documentation-and-adrs` | `aimiddleware skills install arch-graph-review` |
| `e2e-test-arch-review-bridge` | **Dependent** | `e2e-test-scaffold-and-autofix`, `arch-graph-init`/`arch-graph-planner`, `arch-graph-code-review-and-quality` | `aimiddleware skills install e2e-test-arch-review-bridge` |
| `demo-video-creator` | **Dependent** | `arch-graph-init`/`arch-graph-planner` (`graph.json`, `ARCHITECTURE.md`), `uv`, Playwright | `aimiddleware skills install demo-video-creator` |

## Does This Require an MCP Server?

**No.** None of the skills in `ai-middleware-skills` require an external MCP server to download or run:
- Migrated proprietary engines execute **locally inside `vidur`** via `aimiddleware skills exec <slug> --action <act> --json` or each skill's thin `*_client.py` shim (`skills/_shared/vidur_client.py`).
- External agents (Claude Code, OpenCode, Cursor, Windsurf) can *optionally* connect to the built-in local `stdio` MCP bridge (`aimiddleware mcp serve`) or HTTP endpoint (`/api/v2/mcp/skills-tools`) to expose all compiled engines as native MCP tools.
- `aimiddleware-hub-chat-mcp` helps you *configure and manage* MCP servers inside AI Middleware Hub, and `demo-video-creator` / `e2e-test-scaffold-and-autofix` optionally pair with `chrome-devtools-mcp` for live browser inspection.

## Hosting & IP Protection Strategy (Local Compiled Core + Remote MCP)

To protect proprietary algorithms while keeping `ai-middleware-skills` open-source and easy to install (`aimiddleware skills install <slug>`), separate **thin open-source skill definitions** from **compiled/hosted execution engines** across two tiers:

```mermaid
flowchart LR
  subgraph OSS["Open-Source Skill (ai-middleware-skills)"]
    SKILL["SKILL.md + Schemas + Thin Shim"]
  end
  subgraph LOCAL["Tier 1: Local Compiled Core (ai-middleware-core binaries)"]
    CLI["aimiddleware CLI (--json)"]
    VIDUR["Vidur Daemon (port 8000+, compiled binary)\nskills_service + skills_engines + quantum_vault"]
    WORKERS["Internal Daemons: DataS (8001+) / DataC (8002+) / Orchestrator (8003+)"]
    UI["ai-middleware-desktop-ui (TaskSkillsPicker / featureGate)"]
  end
  subgraph CLOUD["Tier 2: Cloud SaaS (Optional)"]
    RMCP["Remote MCP Server (mcp.aimiddleware.io)\nStreamable HTTP + Bearer API Key"]
  end
  SKILL -->|"aimiddleware CLI (--json)"| CLI --> VIDUR
  SKILL -->|"localhost HTTP/MCP (.aimiddleware_daemons.json)"| VIDUR
  UI --> VIDUR
  VIDUR --> WORKERS
  SKILL -.->|"Cloud-only proprietary tools"| RMCP
```

### Tier 1 — Local-First Compiled Core (`vidur` Daemon + Thin `SKILL.md`)

1. **What Stays Open-Source vs. What Moves to `ai-middleware-core`**:
   - **Open-source (`ai-middleware-skills`)**: `SKILL.md` workflow instructions, input/output JSON schemas, unit tests, and thin CLI/HTTP shims.
   - **Proprietary (`ai-middleware-core` compiled binaries)**: Core execution engines (e.g., `packages/vidur/src/vidur/skills_engines/`), graph/triage/solver logic, and local entitlement/license checks (`vidur.quantum_vault` + `featureGate`), packaged into compiled `PyInstaller`/`Nuitka` binaries rather than readable `.py` scripts.
2. **Why `vidur` Is the Single Skills Execution Host**:
   - Out of the 4 compiled daemons (`vidur`, `datas`, `datac`, `orchestrator`), **Vidur** (`vidur.server`, base port `8000`) already owns `vidur/skills_service.py`, `vidur.db`, `/api/v2/skills`, `/api/v2/chat/sessions/{id}/skills`, and `/api/v2/mcp/*`.
   - `vidur` acts as the single local gateway for attached skills and `ai-middleware-desktop-ui`, delegating internally to `datas` (`8001+`), `datac` (`8002+`), and `orchestrator` (`8003+`) as needed.
3. **How Installed Skills Connect Locally**:
   - **CLI Invocation (`--json`)**: `SKILL.md` instructs the agent to run `aimiddleware` CLI commands (e.g., `aimiddleware skills attach <slug>` / `aimiddleware ... --json`), which route via `api_client.py` to the local `vidur` binary.
   - **Localhost HTTP / MCP Discovery**: Thin client shims read `.aimiddleware_daemons.json` (written by `daemon_manager.py`, which auto-shifts the 4-port series by `+10` if ports are busy) to resolve the active `vidur` port and call `http://127.0.0.1:<vidur_port>/api/v2/...` or local MCP tools.

### Tier 2 — Remote MCP Server (`mcp.aimiddleware.io`)

For cloud-only or enterprise SaaS capabilities that must never ship to client hardware:
1. **`ai-middleware-landing-page` (`aimiddleware.io`)**: Hosts docs, user auth, API key issuance, billing, and thin plugin/skill downloads (`public/downloads/`).
2. **Dedicated Remote MCP Server (`mcp.aimiddleware.io`)**: Runs proprietary graph indexing, triage, evaluation, and rendering engines on a dedicated container/VM backend (e.g., Cloud Run, Fly.io, Railway, or VPS) behind a **Streamable HTTP MCP** endpoint authenticated via Bearer API key.

## Antigravity Plugin Bundle (`arch-graph-suite`)

```powershell
# Windows
.\plugins\arch-graph-suite\install.ps1
```
```bash
# macOS / Linux
bash ./plugins/arch-graph-suite/install.sh
```
See [plugins/arch-graph-suite/README.md](plugins/arch-graph-suite/README.md) for the chained stage gates and `-AllIDEs` / `--all-ides` options.

## Scientific Suite Plugin (`scientific-suite`)

`plugins/scientific-suite/` chains 9 literature-grounded scientific and engineering skills (`scientific-orbital-mechanics`, `scientific-aerodynamics-cfd`, `scientific-signal-and-telemetry`, `scientific-drug-discovery`, `scientific-deep-research`, `spatial-sensor-fusion`, `geospatial-3d-simulator`, `parametric-3d-cad-workbench`, `constraint-gated-decision-brief`) with verified formulas (Harris 1978, Tsien 1946, Vallado / WGS 84, Crisp/Romano VLEO ABEP). See [plugins/scientific-suite/README.md](plugins/scientific-suite/README.md).
