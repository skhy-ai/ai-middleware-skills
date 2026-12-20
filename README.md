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
| `arch-graph-init` | **Dependent** | `arch-graph-planner` (`arch_graph.py`), `documentation-and-adrs` | `aimiddleware skills install arch-graph-init` |
| `arch-graph-planner` | **Dependent** | `arch-graph-init` (`graph.json`), `planning-and-task-breakdown`, `documentation-and-adrs` | `aimiddleware skills install arch-graph-planner` |
| `arch-graph-code-review-and-quality` | **Dependent** | `arch-graph-planner` (`graph.json`), `code-review-and-quality` | `aimiddleware skills install arch-graph-code-review-and-quality` |
| `arch-graph-review` | **Dependent** | `arch-graph-planner` (`sync`), `arch-graph-code-review-and-quality`, `documentation-and-adrs` | `aimiddleware skills install arch-graph-review` |
| `e2e-test-arch-review-bridge` | **Dependent** | `e2e-test-scaffold-and-autofix`, `arch-graph-init`/`arch-graph-planner`, `arch-graph-code-review-and-quality` | `aimiddleware skills install e2e-test-arch-review-bridge` |
| `demo-video-creator` | **Dependent** | `arch-graph-init`/`arch-graph-planner` (`graph.json`, `ARCHITECTURE.md`), `uv`, Playwright | `aimiddleware skills install demo-video-creator` |

## Does This Require an MCP Server?

**No.** None of the skills in `ai-middleware-skills` require an MCP server to download or run:
- Skills execute **locally** using `uv`, Python 3.10+, Node.js, or the `aimiddleware` CLI.
- `aimiddleware-hub-chat-mcp` helps you *configure and manage* MCP servers inside AI Middleware Hub, and `demo-video-creator` / `e2e-test-scaffold-and-autofix` optionally pair with `chrome-devtools-mcp` for live browser inspection.

## Hosting & IP Protection Strategy (Remote MCP + Thin Client)

For commercial/IP-protected distribution, separate the **thin local client** from the **proprietary execution engine**:
1. **`ai-middleware-landing-page` (`aimiddleware.io`)**: Hosts docs, user auth, API key issuance, billing, and thin plugin/skill downloads (`public/downloads/`).
2. **Dedicated Remote MCP Server (`mcp.aimiddleware.io`)**: Runs proprietary graph indexing, triage, evaluation, and rendering engines on a dedicated container/VM backend (e.g., Cloud Run, Fly.io, Railway, or VPS) behind a **Streamable HTTP MCP** endpoint authenticated via Bearer API key—keeping core algorithms off client machines.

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
