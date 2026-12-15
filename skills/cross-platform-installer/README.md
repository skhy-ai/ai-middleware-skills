# Cross-Platform Installer Skill (`cross-platform-installer`)

[![License: AGPL v3](https://img.shields.io/badge/License-AGPLv3-blue.svg)](./LICENSE)

A **multi-agent, language-agnostic skill** for AI coding assistants (Antigravity, Claude Code, Cursor, Codex, Gemini CLI, OpenCode, and `aimiddleware` workspaces) that turns **any code repository in any language** into reproducible, security-hardened native installers across **Windows**, **macOS**, and **Linux**.

---

## Key Capabilities

- **Polyglot Language & Monorepo Detection (`inspect`)**:
  Automatically detects Python (`pyproject.toml`, `setup.py`, `requirements.txt`), Node.js/TypeScript (`package.json`), Rust (`Cargo.toml`), Go (`go.mod`), C/C++ (`CMakeLists.txt`, `Makefile`), .NET (`*.csproj`, `*.sln`), polyglot monorepos (`packages/*`, `apps/*`, `services/*`), and custom-build projects.
- **Per-OS Dependency Tiers (`plan-matrix`)**:
  Extracts optional extras/features (e.g., `cpu`, `cuda`, `apple-mlx`) and supports declarative `installer-matrix.json` overrides with `--skip-incompatible` compatibility checks.
- **Service & Remote Endpoint Discovery (`scan-network`)**:
  Scans source code, `Dockerfile`s, and manifests to identify listening service ports, background daemons, and remote update/download/API servers into an editable `network-policy.json`.
- **Least-Privilege OS Firewall & Service Setup (`scaffold`)**:
  Embeds discovered ports and remote hosts into native installers:
  - **Windows**: NSIS Modern UI 2 wizard (`-setup.exe`) with `Restricted Allowlist` / `Air-Gapped` / `Open` modes, `netsh advfirewall` rules, User `PATH`, install logs, and full rule cleanup on uninstall.
  - **macOS**: `.pkg` (`pkgbuild`) with `pfctl` anchor + `socketfilterfw`, optional `LaunchDaemon` `.plist`, and `/var/log/<app>/install.log`.
  - **Linux**: `.deb` (`dpkg-deb`) + `.tar.gz` with `ufw` inbound lockdown / loopback allow in `postinst`, clean `prerm` rollback, and optional `systemd` `.service` unit.
- **Mandatory Native Packager Policy Prompt (`check-packagers`)**:
  When `makensis`, `pkgbuild`, or `dpkg-deb` is missing locally, the skill explains that native packagers configure OS firewall rules, PATH/registry, and uninstallers (whereas `.zip`/`.tar.gz` archives cannot) and lets the user choose to install the native packager or fall back to an archive with a warning.
- **Signing, CycloneDX SBOM & Out-of-Repo Verification (`sbom`, `verify`)**:
  Supports optional Authenticode (`WINDOWS_CERT_PFX`), Apple `productsign` (`APPLE_CODESIGN_ID`), and GPG (`GPG_KEY_ID`) hooks, generates CycloneDX 1.5 JSON SBOMs + `SHA256SUMS.txt`, and smoke-tests built artifacts inside an isolated temporary directory outside the repo.
- **CI Cost & Billing Safety (`plan-matrix` cost fields, scaffolded workflow guards)**:
  Per-target runner/billable-minute estimates (Linux 1×, Windows 2×, macOS 10×), one-OS/one-bundle dispatch inputs, concurrency cancel-in-progress, per-job timeouts, 7-day artifact retention with fail-loud uploads, and a billing preflight canary — distilled from a real budget-exhaustion incident. See `references/cost_and_billing.md` for the full playbook (2 GB split-parts, artifact quotas, harvesting artifacts from failed runs).
- **Multi-Agent Coordinator Architecture**:
  Coordinates `research` (deep service/endpoint audit), `security-auditor` + `security-and-hardening` (firewall/signing gate), `ci-cd-and-automation` (GitHub Actions release matrix), `observability-and-instrumentation`, `uv`, and `git-workflow-and-versioning`.

---

## Installation Across AI Coding Agents

Clone the repository once (for example to `~/skills/cross-platform-installer-skill` or `c:\Projects\cross-platform-installer-skill`), then link or copy it into your preferred agent's skills directory.

### 1. Antigravity

- **Global (all projects)**:
  - **Windows (PowerShell)**:
    ```powershell
    New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.agents\skills" | Out-Null
    New-Item -ItemType Junction -Path "$env:USERPROFILE\.agents\skills\cross-platform-installer" -Target "c:\Projects\cross-platform-installer-skill"
    ```
  - **macOS / Linux**:
    ```bash
    mkdir -p ~/.agents/skills ~/.gemini/config/skills
    ln -sfn /path/to/cross-platform-installer-skill ~/.agents/skills/cross-platform-installer
    ```
- **Project-local**:
  Link or copy into `<your-repo>/.agents/skills/cross-platform-installer`.

### 2. AI Middleware (`aimiddleware`)

In an `aimiddleware` workspace (or any repo managed with it):
- **Global discovery** works automatically once linked at `~/.agents/skills/cross-platform-installer`.
- **Project-local** (pinned to the repo):
  ```powershell
  New-Item -ItemType Directory -Force -Path "c:\Projects\ai-middleware\.agents\skills" | Out-Null
  New-Item -ItemType Junction -Path "c:\Projects\ai-middleware\.agents\skills\cross-platform-installer" -Target "c:\Projects\cross-platform-installer-skill"
  ```
- Always invoke the helper CLI with `uv run --no-project` so `uv` does not attempt to sync `ai-middleware`'s `pyproject.toml`:
  ```powershell
  uv run --no-project "$env:USERPROFILE\.agents\skills\cross-platform-installer\scripts\installer_cli.py" inspect --repo . --output .build/inspect.json
  ```

### 3. Claude Code

- **Global**:
  ```bash
  mkdir -p ~/.claude/skills
  ln -sfn /path/to/cross-platform-installer-skill ~/.claude/skills/cross-platform-installer
  ```
- **Project-local**:
  ```bash
  mkdir -p .claude/skills
  ln -sfn /path/to/cross-platform-installer-skill .claude/skills/cross-platform-installer
  ```

### 4. Cursor

Cursor supports Agent Skills in `.cursor/skills/` and `.agents/skills/`:
- **Global**:
  ```bash
  mkdir -p ~/.cursor/skills
  ln -sfn /path/to/cross-platform-installer-skill ~/.cursor/skills/cross-platform-installer
  ```
- **Project-local**:
  ```bash
  mkdir -p .cursor/skills
  ln -sfn /path/to/cross-platform-installer-skill .cursor/skills/cross-platform-installer
  ```
  *(On Windows PowerShell, use `New-Item -ItemType Junction` in place of `ln -sfn`.)*

### 5. Codex CLI / Gemini CLI / OpenCode

| Agent CLI | Global Skill Path | Project-Local Skill Path |
|---|---|---|
| **Codex CLI** | `~/.agents/skills/cross-platform-installer` | `.agents/skills/cross-platform-installer` |
| **Gemini CLI** | `~/.gemini/skills/cross-platform-installer` | `.gemini/skills/cross-platform-installer` |
| **OpenCode** | `~/.config/opencode/skills/cross-platform-installer` | `.opencode/skills/cross-platform-installer` |

---

## Quick Start CLI Pipeline

```powershell
# 1. Inspect repo languages, entrypoints, and optional extras
uv run --no-project scripts/installer_cli.py inspect --repo /path/to/repo --output .build/inspect.json

# 2. Discover services, listen ports, and remote update/download hosts
uv run --no-project scripts/installer_cli.py scan-network --repo /path/to/repo --output .build/network-policy.json

# 3. Check native packagers per OS (local-buildable here vs CI-runner foreign OSes)
uv run --no-project scripts/installer_cli.py check-packagers --output .build/packagers.json

# 4. Plan OS x dependency bundle matrix
uv run --no-project scripts/installer_cli.py plan-matrix --inspect .build/inspect.json --oses windows,macos,linux --skip-incompatible --output .build/matrix.json

# 5. Scaffold OS installer scripts + GitHub Actions release workflow
uv run --no-project scripts/installer_cli.py scaffold --matrix .build/matrix.json --network-policy .build/network-policy.json --repo /path/to/repo --target-dir /path/to/repo/scripts/installers --include-ci --output .build/scaffold.json

# 6. Generate CycloneDX 1.5 SBOM
uv run --no-project scripts/installer_cli.py sbom --repo /path/to/repo --matrix .build/matrix.json --output .build/sbom.json

# 7. Smoke-verify a built artifact outside the repo
uv run --no-project scripts/installer_cli.py verify --artifact dist/installers/windows/app-core.zip --smoke-cmd "app.exe --help" --output .build/verify.json
```

---

## Repository Structure

```text
cross-platform-installer-skill/
├── LICENSE                           # GNU Affero General Public License v3.0 (AGPL-3.0)
├── README.md
├── SKILL.md                          # Multi-agent skill instructions & rules
├── scripts/
│   └── installer_cli.py              # Stdlib-only Python CLI
├── references/
│   ├── adapters.md                   # Language & bundler adapter matrix (incl. cross-compile limits)
│   ├── cost_and_billing.md           # CI minutes, budgets, quotas, 2GB splits & harvest playbook
│   ├── installer_matrix_schema.md    # Optional installer-matrix.json schema
│   ├── multi_agent_workflow.md       # Subagent & sibling skill delegation
│   └── network_and_firewall.md       # Service/endpoint discovery & firewall modes
├── templates/
│   ├── release-installers.yml.tmpl   # GitHub Actions multi-OS release matrix
│   ├── windows/                      # NSIS wizard, PowerShell builder & bootstrap
│   ├── macos/                        # pkgbuild + pfctl/LaunchDaemon & bootstrap
│   └── linux/                        # dpkg-deb + ufw/systemd + tar.gz & bootstrap
└── tests/
    └── test_installer_cli.py         # Automated pytest suite
```

---

## Running Tests

```powershell
uv run --no-project --with pytest pytest tests/test_installer_cli.py -v
```

---

## License

This project is licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)** — see the [LICENSE](./LICENSE) file for the full text.
