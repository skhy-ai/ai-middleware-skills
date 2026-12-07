# AI Middleware Skills (`skhy-ai/ai-middleware-skills`)

Official agentic skills repository for **AI Middleware** (`aimiddleware`), **Demo Video Creator**, and **Scientific & Domain** workflows.

## Install Any Skill via AI Middleware CLI

```bash
aimiddleware skills install <skill-name>
```

For example:

```bash
aimiddleware skills install demo-video-creator
aimiddleware skills install aimiddleware-setup-and-tiers
aimiddleware skills install scientific-drug-discovery
```

You can also browse all available tools and copy install commands on the AI Middleware Landing Page (`/tools`).

## Included Skills

| Skill | Category | Install Command |
|---|---|---|
| `demo-video-creator` | Media & Demo | `aimiddleware skills install demo-video-creator` |
| `cross-platform-installer` | CLI & Ops | `aimiddleware skills install cross-platform-installer` |
| `ai-search-seo-geo` | Web & Growth | `aimiddleware skills install ai-search-seo-geo` |
| `repo-history-sanitizer` | CLI & Ops | `aimiddleware skills install repo-history-sanitizer` |
| `cloud-security-posture-audit` | Security & Ops | `aimiddleware skills install cloud-security-posture-audit` |
| `i18n-theme-parity` | Web & Growth | `aimiddleware skills install i18n-theme-parity` |
| `llm-eval-probe-architect` | AI & Eval | `aimiddleware skills install llm-eval-probe-architect` |
| `electron-desktop-ship` | CLI & Ops | `aimiddleware skills install electron-desktop-ship` |
| `repo-to-whitepaper-pitch` | Docs & Pitch | `aimiddleware skills install repo-to-whitepaper-pitch` |
| `geospatial-3d-simulator` | Scientific & Domain | `aimiddleware skills install geospatial-3d-simulator` |
| `aimiddleware-setup-and-tiers` | CLI & Ops | `aimiddleware skills install aimiddleware-setup-and-tiers` |
| `aimiddleware-network-firewall` | CLI & Ops | `aimiddleware skills install aimiddleware-network-firewall` |
| `aimiddleware-vault-and-keys` | CLI & Ops | `aimiddleware skills install aimiddleware-vault-and-keys` |
| `aimiddleware-recipes-and-data` | CLI & Ops | `aimiddleware skills install aimiddleware-recipes-and-data` |
| `aimiddleware-hub-chat-mcp` | CLI & Ops | `aimiddleware skills install aimiddleware-hub-chat-mcp` |
| `scientific-drug-discovery` | Scientific & Domain | `aimiddleware skills install scientific-drug-discovery` |
| `scientific-deep-research` | Scientific & Domain | `aimiddleware skills install scientific-deep-research` |
| `scientific-orbital-mechanics` | Scientific & Domain | `aimiddleware skills install scientific-orbital-mechanics` |
| `scientific-aerodynamics-cfd` | Scientific & Domain | `aimiddleware skills install scientific-aerodynamics-cfd` |
| `spatial-sensor-fusion` | Scientific & Domain | `aimiddleware skills install spatial-sensor-fusion` |
| `ai-provider-gateway-routing` | AI & Eval | `aimiddleware skills install ai-provider-gateway-routing` |
| `commerce-marketplace-checkout` | Web & Growth | `aimiddleware skills install commerce-marketplace-checkout` |
| `docs-hub-and-pdf-viewer` | Docs & Pitch | `aimiddleware skills install docs-hub-and-pdf-viewer` |
| `supabase-auth-email-migration` | Security & Ops | `aimiddleware skills install supabase-auth-email-migration` |
| `arch-graph-init` | CLI & Ops | `aimiddleware skills install arch-graph-init` |
| `arch-graph-planner` | CLI & Ops | `aimiddleware skills install arch-graph-planner` |
| `arch-graph-review` | CLI & Ops | `aimiddleware skills install arch-graph-review` |
| `arch-graph-code-review-and-quality` | CLI & Ops | `aimiddleware skills install arch-graph-code-review-and-quality` |

## Antigravity Plugin Bundle (`arch-graph-suite`)

`plugins/arch-graph-suite/` is a self-sustained plugin bundling `arch-graph-init`, `arch-graph-planner`, `arch-graph-code-review-and-quality`, `arch-graph-review`, `planning-and-task-breakdown`, `documentation-and-adrs`, `code-review-and-quality`, and the chaining state machine (`rules/AGENTS.md`).

```powershell
# Windows
.\plugins\arch-graph-suite\install.ps1
```
```bash
# macOS / Linux
bash ./plugins/arch-graph-suite/install.sh
```
See [plugins/arch-graph-suite/README.md](plugins/arch-graph-suite/README.md) for the chained stage gates and `-AllIDEs` / `--all-ides` options.
