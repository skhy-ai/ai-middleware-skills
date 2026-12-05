---
name: cross-platform-installer
license: AGPL-3.0
description: >-
  Multi-agent cross-platform installer skill for any code repository in any
  language. Inspects languages and dependency tiers, discovers services, listen
  ports, and remote update/download hosts, enforces least-privilege OS firewall
  policies (Windows netsh, macOS pfctl/socketfilterfw, Linux ufw), scaffolds
  native installers (NSIS, pkg, deb, zip/tar.gz) with signing, SBOM, and
  service registration, and smoke-verifies artifacts outside the repo.
---

# Cross-Platform Installer Builder

## Overview

`cross-platform-installer` acts as a **coordinator skill** that orchestrates specialist subagents, sibling skills, and a stdlib-only Python CLI (`scripts/installer_cli.py`) to build secure, reproducible, OS-native installers for any repository in any language.

## Dependencies (Multi-Agent & Sibling Skills)

Invoke and coordinate these skills/subagents rather than reimplementing their capabilities:

- **`uv`**: Ensure `uv` is installed and on `PATH`. Always pass `--no-project` when running `installer_cli.py` inside a target repository.
- **`research` subagent**: On complex or polyglot repositories, delegate semantic verification of `network-policy.json` (confirming service entrypoints, dynamic port bindings, and remote update/download endpoints).
- **`security-auditor` subagent + `security-and-hardening` skill**: Audit `network-policy.json` for least-privilege firewall rules, verify no secrets/keys are bundled, and validate code-signing & CycloneDX SBOM outputs before release.
- **`ci-cd-and-automation` skill**: Customize GitHub Actions release gates, signing secrets (`WINDOWS_CERT_PFX`, `APPLE_CODESIGN_ID`, `GPG_KEY_ID`), and `SHA256SUMS.txt` publishing.
- **`observability-and-instrumentation` skill**: Ensure generated installers and registered services emit structured install/health logs (`$LOCALAPPDATA\<app>\logs\install.log` on Windows, `/var/log/<app>/install.log` on macOS/Linux).
- **`git-workflow-and-versioning` skill**: Manage semantic version tags (`v*`) that trigger `.github/workflows/release-installers.yml`.

## Multi-Agent Workflow

1. **Inspect & Discover Services/Network**:
   ```powershell
   uv run --no-project "<skill_dir>/scripts/installer_cli.py" inspect --repo . --output .build/inspect.json
   uv run --no-project "<skill_dir>/scripts/installer_cli.py" scan-network --repo . --output .build/network-policy.json
   ```
   - For complex repos, invoke the **`research` subagent** to review `.build/network-policy.json` and confirm all service ports, background daemons, and remote update/download servers.
2. **Security Audit Gate**:
   - Invoke the **`security-auditor` subagent** (with `security-and-hardening`) to review `.build/network-policy.json` before scaffolding firewall rules.
3. **Plan Matrix & Scaffold**:
   ```powershell
   uv run --no-project "<skill_dir>/scripts/installer_cli.py" plan-matrix --inspect .build/inspect.json --oses windows,macos,linux --skip-incompatible --output .build/matrix.json
   uv run --no-project "<skill_dir>/scripts/installer_cli.py" scaffold --matrix .build/matrix.json --network-policy .build/network-policy.json --repo . --target-dir scripts/installers --include-ci --output .build/scaffold.json
   ```
4. **Check Native Packagers & Build**:
   ```powershell
   uv run --no-project "<skill_dir>/scripts/installer_cli.py" check-packagers --output .build/packagers.json
   ```
   - Follow the **Mandatory Native Packager Policy Prompt** below before installing missing packagers or falling back to `.zip`/`.tar.gz`.
5. **SBOM & Out-of-Repo Smoke Verification**:
   ```powershell
   uv run --no-project "<skill_dir>/scripts/installer_cli.py" sbom --repo . --matrix .build/matrix.json --output .build/sbom.json
   uv run --no-project "<skill_dir>/scripts/installer_cli.py" verify --artifact dist/installers/windows/app-core.zip --smoke-cmd "app.exe --help" --output .build/verify.json
   ```

## Utility Scripts

- `inspect --repo <path> --output <inspect.json>`: Detects language ecosystems (`python`, `node`, `rust`, `go`, `cpp`, `dotnet`, `custom`), polyglot subpackages, entrypoints, and optional extras.
- `scan-network --repo <path> --output <network-policy.json>`: Scans source, Dockerfiles, and manifests for listening ports, background services, and remote update/download/API hosts.
- `check-packagers --output <packagers.json>`: Checks `makensis` (Windows), `pkgbuild` (macOS), and `dpkg-deb` + `tar` (Linux).
- `plan-matrix --inspect <inspect.json> --oses <list> --output <matrix.json> [--config <installer-matrix.json>] [--skip-incompatible]`: Plans OS x dependency bundles.
- `scaffold --matrix <matrix.json> --repo <path> --target-dir <dir> --output <scaffold.json> [--network-policy <network-policy.json>] [--include-ci] [--force]`: Renders OS scripts, NSIS/pkg/deb firewall & service hooks, and CI workflow.
- `sbom --repo <path> --output <sbom.json> [--matrix <matrix.json>]`: Generates a CycloneDX 1.5 JSON SBOM and artifact SHA-256 inventory.
- `verify --artifact <path> --output <verify.json> [--smoke-cmd <cmd>]`: Computes SHA-256 and runs smoke checks inside an isolated temporary directory outside the repo.

## Error Handling & Native Packager Policy

1. **Missing Native Packager (`makensis` / `pkgbuild` / `dpkg-deb`) — Mandatory User Prompt**:
   - Native packagers (`NSIS` `.exe`, macOS `.pkg`, Linux `.deb`) can configure OS firewall rules, PATH/registry entries, OS services, and clean uninstallers, whereas a plain `.zip` / `.tar.gz` archive cannot.
   - When missing locally, **prompt the user** before proceeding:
     - **If user agrees**: install the native packager (`-InstallPackager` / `--install-packager`) and build the native installer.
     - **If user declines**: emit a warning about missing firewall/policy/uninstaller configuration and pass `-FallbackArchive` / `--fallback-archive` to generate a `.zip` / `.tar.gz` archive.
2. **Least-Privilege Firewall Modes**:
   - `restricted-allowlist` (default): Blocks unsolicited external inbound traffic on discovered service ports (loopback allowed), permits discovered remote update/download hosts.
   - `air-gapped`: Blocks outbound network traffic for the installed binary.
   - `open`: Standard allow rules.
   - All firewall rules are removed cleanly on uninstall (`Section "Uninstall"` / `prerm`).
3. **Code Signing**: Signing hooks (`WINDOWS_CERT_PFX`, `APPLE_CODESIGN_ID`, `GPG_KEY_ID`) run automatically when credentials are present and warn-skip locally when absent.

## Common Mistakes

- **Running `uv run` without `--no-project` inside a target repo**: Always pass `--no-project`.
- **Testing built binaries inside the repo root**: Always run `verify` in an isolated temp directory.
- **Opening all ports or skipping uninstall cleanup**: Always route discovered ports/hosts through `network-policy.json` and verify uninstall rules remove what install created.
