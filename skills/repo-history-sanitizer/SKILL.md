---
name: repo-history-sanitizer
license: AGPL-3.0
description: >-
  Scan git repositories and unpushed commits for oversized binary blobs
  (>50 MB, HTTP 408 / GitHub 100 MB push failures), accidental secret/key
  files (*.key, *.vault, .env, private keys), and .git/objects or Git LFS
  cache bloat. Guides safe unpushed history cleanup, non-destructive
  gc/LFS pruning, and .gitignore / Git LFS retention hardening.
---

# Repository History Sanitizer

## Overview

Prevents failed `git push` (`HTTP 408`, `GH001 Large files detected`), accidental credential leaks, and multi-GB `.git` / `.git/lfs` disk bloat across single repos or multi-repo workspaces.

## Workflow

1. **Scan Staged & Unpushed Objects**:
   ```powershell
   python "<skill_dir>/scripts/repo_sanitize.py" scan --repo . --base main --max-mb 50 --output .build/sanitize.json
   ```
2. **Audit `.git/objects` & `.git/lfs/objects` Bloat** (single `--repo` or `--workspace`):
   ```powershell
   python "<skill_dir>/scripts/repo_sanitize.py" audit --workspace . --output .build/git-audit.json
   ```
3. **Clean Up Stale Objects & LFS Cache** (dry-run by default; pass `--execute` to run, add `--prune-now` to expire reflogs & unreachable loose objects immediately without rewriting commit history):
   ```powershell
   python "<skill_dir>/scripts/repo_sanitize.py" cleanup --workspace . --execute --prune-now --output .build/git-cleanup.json
   ```
4. **Harden `.gitignore`, `.gitattributes`, & LFS Retention**:
   - Configure tight local LFS retention (`lfs.pruneoffsetdays=1`, `lfs.fetchrecentrefsdays=0`, `lfs.fetchrecentcommitsdays=0`):
     ```powershell
     python "<skill_dir>/scripts/repo_sanitize.py" harden-lfs --workspace .
     ```
   - Ignore build/installer outputs (`dist/installers/`, `*.deb`, `*.pkg`, `*.tar.gz`) if published via CI releases.
   - Track intentional release binaries with Git LFS (`git lfs track "*.exe"`).
   - Never commit `*.key`, `*.vault`, `.env`, or private key PEMs (see `references/git_history_cleanup.md`).
5. **Resolve Oversized Binaries in Unpushed Commits** (if `scan` reports unpushed blobs):
   - **If squashing is acceptable** (preserves all working-tree files on disk):
     ```powershell
     git reset --soft main
     git restore --staged <artifact_dir>/
     # Add <artifact_dir>/ to .gitignore, then re-commit
     ```
   - **If preserving intermediate commits** (uses `git-filter-repo`):
     ```powershell
     git filter-repo --refs main..HEAD --path <artifact_dir>/ --invert-paths
     ```
