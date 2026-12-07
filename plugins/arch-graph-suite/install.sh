#!/usr/bin/env bash
set -euo pipefail

BUNDLE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_DEST="$HOME/.gemini/config/plugins/arch-graph-suite"
ALL_IDES=false
if [[ "${1:-}" == "--all-ides" ]]; then
  ALL_IDES=true
fi

# 1. Install full self-sustained Antigravity plugin (no duplicate copies in ~/.agents/skills)
rm -rf "$PLUGIN_DEST"
mkdir -p "$PLUGIN_DEST"
for item in plugin.json README.md rules skills; do
  if [ -e "$BUNDLE_ROOT/$item" ]; then
    cp -r "$BUNDLE_ROOT/$item" "$PLUGIN_DEST/"
  fi
done
echo "[OK] Installed self-sustained Antigravity plugin to $PLUGIN_DEST"

# 2. Optional: sync bundled skills to other agent CLIs / IDEs only when --all-ides is passed
if [ "$ALL_IDES" = true ]; then
  SKILL_ROOTS=("$HOME/.agents/skills" "$HOME/.claude/skills" "$HOME/.codeium/windsurf/skills" "$HOME/.cursor/skills")
  for root in "${SKILL_ROOTS[@]}"; do
    mkdir -p "$root"
    for skill_dir in "$BUNDLE_ROOT"/skills/*; do
      [ -d "$skill_dir" ] || continue
      name="$(basename "$skill_dir")"
      rm -rf "$root/$name"
      cp -r "$skill_dir" "$root/$name"
    done
    echo "[OK] Synced bundled skills to $root"
  done
fi
