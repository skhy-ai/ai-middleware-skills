---
name: repo-history-sanitizer
license: AGPL-3.0
description: >-
  Scan git repositories and unpushed commits for oversized binary blobs
  (>50 MB, HTTP 408 / GitHub 100 MB push failures) and accidental secret/key
  files (*.key, *.vault, .env, private keys). Guides safe unpushed history
  cleanup and .gitignore / Git LFS hardening without destroying local artifacts.
---

# Repository History Sanitizer

## Overview

Prevents failed `git push` (`HTTP 408`, `GH001 Large files detected`) and accidental credential leaks by scanning staged files and unpushed commits before pushing.

## Workflow

1. **Scan Staged & Unpushed Objects**:
   ```powershell
   python "<skill_dir>/scripts/repo_sanitize.py" scan --repo . --base main --max-mb 50 --output .build/sanitize.json
   ```
2. **Resolve Oversized Binaries in Unpushed Commits**:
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
3. **Harden `.gitignore` & `.gitattributes`**:
   - Ignore build/installer outputs (`dist/installers/`, `*.deb`, `*.pkg`, `*.tar.gz`) if published via CI releases.
   - Track intentional release binaries with Git LFS (`git lfs track "*.exe"`).
   - Never commit `*.key`, `*.vault`, `.env`, or private key PEMs (see `references/git_history_cleanup.md`).
