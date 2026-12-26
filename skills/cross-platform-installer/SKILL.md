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

`cross-platform-installer` acts as a **coordinator skill** that orchestrates specialist subagents, sibling skills, and a stdlib-only Python CLI (`scripts/installer_client.py`) to build secure, reproducible, OS-native installers for any repository in any language.

## Dependencies (Multi-Agent & Sibling Skills)

Invoke and coordinate these skills/subagents rather than reimplementing their capabilities:

- **`uv`**: Ensure `uv` is installed and on `PATH`. Always pass `--no-project` when running `installer_client.py` inside a target repository.
- **`research` subagent**: On complex or polyglot repositories, delegate semantic verification of `network-policy.json` (confirming service entrypoints, dynamic port bindings, and remote update/download endpoints).
- **`security-auditor` subagent + `security-and-hardening` skill**: Audit `network-policy.json` for least-privilege firewall rules, verify no secrets/keys are bundled, and validate code-signing & CycloneDX SBOM outputs before release.
- **`ci-cd-and-automation` skill**: Customize GitHub Actions release gates, signing secrets (`WINDOWS_CERT_PFX`, `APPLE_CODESIGN_ID`, `GPG_KEY_ID`), and `SHA256SUMS.txt` publishing.
- **`observability-and-instrumentation` skill**: Ensure generated installers and registered services emit structured install/health logs (`$LOCALAPPDATA\<app>\logs\install.log` on Windows, `/var/log/<app>/install.log` on macOS/Linux).
- **`git-workflow-and-versioning` skill**: Manage semantic version tags (`v*`) that trigger `.github/workflows/release-installers.yml`.

## Multi-Agent Workflow

1. **Inspect & Discover Services/Network**:
   ```powershell
   uv run --no-project "<skill_dir>/scripts/installer_client.py" inspect --repo . --output .build/inspect.json
   uv run --no-project "<skill_dir>/scripts/installer_client.py" scan-network --repo . --output .build/network-policy.json
   ```
   - For complex repos, invoke the **`research` subagent** to review `.build/network-policy.json` and confirm all service ports, background daemons, and remote update/download servers.
2. **Security Audit Gate**:
   - Invoke the **`security-auditor` subagent** (with `security-and-hardening`) to review `.build/network-policy.json` before scaffolding firewall rules.
3. **Plan Matrix & Scaffold**:
   ```powershell
   uv run --no-project "<skill_dir>/scripts/installer_client.py" plan-matrix --inspect .build/inspect.json --oses windows,macos,linux --skip-incompatible --output .build/matrix.json
   uv run --no-project "<skill_dir>/scripts/installer_client.py" scaffold --matrix .build/matrix.json --network-policy .build/network-policy.json --repo . --target-dir scripts/installers --include-ci --output .build/scaffold.json
   ```
4. **Check Native Packagers & Build**:
   ```powershell
   uv run --no-project "<skill_dir>/scripts/installer_client.py" check-packagers --output .build/packagers.json
   ```
   - Follow the **Mandatory Native Packager Policy Prompt** below before installing missing packagers or falling back to `.zip`/`.tar.gz`.
5. **SBOM & Out-of-Repo Smoke Verification**:
   ```powershell
   uv run --no-project "<skill_dir>/scripts/installer_client.py" sbom --repo . --matrix .build/matrix.json --output .build/sbom.json
   uv run --no-project "<skill_dir>/scripts/installer_client.py" verify --artifact dist/installers/windows/app-core.zip --smoke-cmd "app.exe --help" --output .build/verify.json
   ```

## Utility Scripts

- `inspect --repo <path> --output <inspect.json>`: Detects language ecosystems (`python`, `node`, `rust`, `go`, `cpp`, `dotnet`, `custom`), polyglot subpackages, entrypoints, and optional extras.
- `scan-network --repo <path> --output <network-policy.json>`: Scans source, Dockerfiles, and manifests for listening ports, background services, and remote update/download/API hosts.
- `check-packagers --output <packagers.json>`: Checks `makensis` (Windows), `pkgbuild` (macOS), and `dpkg-deb` + `tar` (Linux) on this host, and also reports the per-OS matrix (`packagers_by_os`, `local_buildable`, `notes`). `all_ready` keeps host-OS-only semantics — it does **not** mean foreign OSes are buildable here.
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

## Cost & Billing Safety (Mandatory)

CI minutes are billed per job actually run — including failed and cancelled jobs; skipped jobs bill 0. Multipliers: **Linux 1×, Windows 2×, macOS 10×**. Full playbook: `references/cost_and_billing.md`. Non-negotiable rules:

1. **Estimate before dispatch**: `plan-matrix` emits `runner`, `billable_multiplier`, and `build_location` (`local` vs `ci-runner`) per target plus `ci_cost_notes` for foreign OSes. Sum estimated minutes × multiplier and show the user before any full-matrix run.
2. **One OS, one bundle**: The scaffolded workflow takes `os` and `bundle` dispatch inputs — debug with a single job (e.g. `os=linux bundle=core`). Never debug workflow changes with `os=all`.
3. **Guards stay on**: The generated workflow ships `concurrency: cancel-in-progress: true` (a new dispatch cancels the previous run instead of stacking billable matrices) and per-job `timeout-minutes` (Windows 45 / macOS 30 / Linux 60) instead of GitHub's 360-minute default. Do not remove them.
4. **Billing preflight canary**: Before a multi-OS matrix, dispatch the cheapest single job first. Jobs dying in seconds with the annotation *"The job was not started because recent account payments have failed or your spending limit needs to be increased"* mean the account's payment method or Actions budget/spending limit blocks runners — **stop dispatching** and send the user to GitHub **Settings → Billing and plans** (fix payment method, raise the Actions budget). Only the account owner can do this.
5. **Publish failure ≠ rebuild**: If build jobs succeeded but publish/transfer failed, use `gh run rerun --failed` or harvest artifacts (below) — never a fresh full dispatch.
6. **Tag discipline**: `v*` tag pushes run **all** jobs. Reserve tags for final releases; hotfixes and debugging go through `workflow_dispatch` with `os`/`bundle`.
7. **Local-first**: Build the host OS natively on the dev machine (free); CI only for foreign OSes. Keep the macOS matrix minimal (10×) and never smoke-test on macOS runners.
8. **Budgets**: Recommend an account budget cap with 50%/80% alerts. Included minutes and budgets reset monthly — plan release timing around the reset when close to the cap.

## Artifact Limits, Quotas & Harvesting

- **2 GB single-file ceiling**: GitHub Release assets and Git LFS both reject files over 2,147,483,648 bytes. Oversized installers must be split (`split -b 1000M`) into numbered parts with a `<file>.sha256` sidecar and documented reassembly (`cat <file>.part* > <file>`, then `sha256sum -c`). **Fail loudly** on oversized uploads — never silently skip one; gate download links until the parts are verified present.
- **Artifact storage quota**: `upload-artifact` counts against account storage. The scaffolded workflow sets `retention-days: 7` and `if-no-files-found: error` (a `warn` hides missing builds). Prefer publishing large assets directly to the Release from the build job; prune stale artifacts when quota blocks uploads.
- **Harvest before rebuild**: Artifacts from a failed run remain downloadable until retention expires (`gh run download <run-id>`). Inspect per-job results (`gh api repos/<owner>/<repo>/actions/runs/<id>/jobs`) before deciding anything needs rebuilding — a run whose only failure is the publish job usually needs no rebuild at all.
- **Verify before linking**: HEAD-check every published download URL (200 + expected size) and smoke-run the binary outside the repo before enabling site/download links.

## Common Mistakes

- **Running `uv run` without `--no-project` inside a target repo**: Always pass `--no-project`.
- **Testing built binaries inside the repo root**: Always run `verify` in an isolated temp directory.
- **Opening all ports or skipping uninstall cleanup**: Always route discovered ports/hosts through `network-policy.json` and verify uninstall rules remove what install created.
- **Debugging CI with full-matrix dispatches**: One evening of repeated `os=all` runs (overlapping, macOS at 10×) can exhaust a monthly budget. Single OS + single bundle per debug run; cancel-in-progress and job timeouts are load-bearing, not decoration.
- **Assuming native bundlers cross-compile**: PyInstaller cannot produce a Mach-O binary on Windows/Linux or an ELF on macOS — it is host-native only (see `references/adapters.md`). A local macOS build requires a macOS host or CI runner; `pkgbuild` exists only on macOS.
- **Reading `all_ready` as “every OS builds here”**: It only covers the host OS packager. Use `local_buildable` / `packagers_by_os` for the per-OS truth.
- **Re-dispatching fresh after a publish-only failure**: Rerun failed jobs or harvest artifacts instead of paying to rebuild everything.
- **Silent artifact warnings**: `if-no-files-found: warn` hides missing builds until users hit dead download links. Keep `error`.
