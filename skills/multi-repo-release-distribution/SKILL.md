---
name: multi-repo-release-distribution
license: AGPL-3.0
description: >-
  End-to-end multi-repo release and landing-page distribution workflow for
  CLI, GUI, and Electron cross-platform installers. Delegates building/packaging
  to cross-platform-installer and electron-desktop-ship, delegates >50 MB blob
  and secret scanning to repo-history-sanitizer, and orchestrates multi-source
  harvesting, >2 GB splitting, hybrid GitHub Releases + Git LFS worktree
  staging, HEAD-verified download links, and PR promotion.
---

# Multi-Repo Release & Landing-Page Distribution

## Overview

`multi-repo-release-distribution` is a thin orchestration layer that bridges **building** installers (CLI, GUI, Electron) and **publishing & linking** them on a separate landing-page or distribution repository without duplicating build or git-hygiene tooling.

## Delegation to Sibling Skills (Zero Duplication)

Do **not** reimplement build, packaging, or git-blob scanning here — invoke the sibling skill for each concern:

- **CLI / Service Installers** (`.exe`, `.pkg`, `.deb`, `.tar.gz`, SBOM, CI billing guards) -> **`cross-platform-installer`**
- **GUI / Electron Desktop Installers** (React/Vite + `electron-builder` NSIS `.exe`, `.dmg`, `.deb`, `.AppImage`, CSP & E2E parity) -> **`electron-desktop-ship`**
- **>50 MB Blob & Secret Scanning / Git History Cleanup** (`repo_sanitize.py scan`, `.gitignore` / `.gitattributes` hardening) -> **`repo-history-sanitizer`**
- **Semantic Tags & Branch Hygiene** (`v*` tags, release notes) -> **`git-workflow-and-versioning`**

## Architecture & Delivery Modes

Three delivery modes are supported via `--mode` (default: `hybrid`):

1. **`hybrid` (Recommended)**:
   - Installers **>100 MB** (or split >2 GB parts) -> **`gh release upload`** on the release repo (`github.com/<owner>/<repo>/releases/download/<tag>/<file>`), automatically prefixing colliding filenames (e.g., `cli-setup.exe`, `electron-setup.exe`).
   - Smaller binaries, CLI archives, and demo media (`.webm`/`.mp4`) **<=100 MB** -> **Git LFS worktree** on the landing repo (`media.githubusercontent.com/media/<owner>/<landing-repo>/<branch>/public/downloads/<component>/...`).
2. **`github-releases`**: Routes 100% of artifacts to GitHub Releases; keeps the landing repo completely binary-free.
3. **`lfs-worktree`**: Stages all artifacts under `<component>/` on an isolated `git worktree` branch tracked by `.gitattributes` Git LFS, with a post-build prune script (e.g., `scripts/ensure-publish.js`) stripping binaries from web-host `dist/` output.

## Workflow (4 Stages)

### Stage 1 — Preflight & Repo Sanitization
1. Run **`repo-history-sanitizer`** (`repo_sanitize.py scan`) on each repo for >50 MB non-LFS blobs and secrets.
2. Run `release_flow_cli.py preflight` to verify `gh auth` account, `git-lfs`, and no stale `.git/index.lock` files:

```powershell
python "<skill_dir>/scripts/release_flow_cli.py" preflight `
  --repo ../ai-middleware-core `
  --repo ../ai-middleware-desktop-ui `
  --landing-repo ../ai-middleware-landing-page `
  --expected-gh-user skhy-ai `
  --output .build/preflight.json
```

If `gh_active_user` mismatches `--expected-gh-user`, switch immediately with `gh auth switch --user <user>`.

### Stage 2 — Multi-Source Harvest & Split (`harvest`)
After **`cross-platform-installer`** and/or **`electron-desktop-ship`** produce their artifacts, collect all labeled sources (`--source <component>=<dir>` or `--gh-run <component>:<owner/repo>:<run-id>`), generate `.sha256` sidecars, and split any artifact over 2000 MiB into 1000 MiB `.part00`.. chunks + `REASSEMBLE.md`:

```powershell
python "<skill_dir>/scripts/release_flow_cli.py" harvest `
  --source cli=../ai-middleware-core/dist/installers `
  --source electron=../ai-middleware-desktop-ui/dist-electron `
  --dest-dir .build/release-stage `
  --output .build/harvest-manifest.json
```

### Stage 3 — Stage & Publish (`stage-publish`)
Dry-run first (default) to inspect routing and URLs; pass `--execute` to create/upload the GitHub Release and/or stage, commit, and push the isolated landing worktree:

```powershell
python "<skill_dir>/scripts/release_flow_cli.py" stage-publish `
  --mode hybrid `
  --manifest .build/harvest-manifest.json `
  --version 0.3.0 `
  --landing-repo ../ai-middleware-landing-page `
  --landing-repo-slug skhy-ai/ai-middleware-landing-page `
  --release-repo-slug skhy-ai/ai-middleware `
  --worktree-dir ../landing-transfer-0.3.0 `
  --branch installers/rebuild-0.3.0 `
  --output .build/publish-plan.json
```

### Stage 4 — Verify Links & Promote via PR (`verify-links`)
HEAD-check every published URL (`200 OK` + `Content-Length` match), verify the web-host binary prune script exists, update the landing manifest (`src/data/download-artifacts.ts` or equivalent), and open the PR to `main` only after verification passes:

```powershell
python "<skill_dir>/scripts/release_flow_cli.py" verify-links `
  --manifest .build/publish-plan.json `
  --landing-repo ../ai-middleware-landing-page `
  --prune-script ../ai-middleware-landing-page/scripts/ensure-publish.js `
  --open-pr --base-branch main --head-branch installers/rebuild-0.3.0 `
  --pr-title "release(v0.3.0): update verified CLI and Electron installer links" `
  --output .build/verify-links.json
```

### Stage 5 — Post-Release `.git` & LFS Hygiene
After release PRs merge, prune stale `.git/lfs/objects` and loose `.git/objects` on the build and landing repositories using `repo-history-sanitizer` so multi-GB installer caches do not accumulate locally:

```powershell
python "<repo-history-sanitizer>/scripts/repo_sanitize.py" cleanup --repo ../ai-middleware-core --repo ../ai-middleware-landing-page --execute --prune-now
python "<repo-history-sanitizer>/scripts/repo_sanitize.py" harden-lfs --repo ../ai-middleware-core --repo ../ai-middleware-landing-page
```

## AI Middleware Workspace Defaults

See `references/ai_middleware_defaults.md` for the concrete `skhy-ai` repo/worktree/branch mapping (`ai-middleware-core`, `ai-middleware-desktop-ui`, `ai-middleware-landing-page`, `ai-middleware-landing-installers`, `landing-transfer-0.3.0`, `ai-middleware-skills`).
