---
name: aimiddleware-network-firewall
description: >-
  Manage Vidur application-layer network connectivity policies (online,
  model-download-only, air-gapped) and OS-native firewall rules for AI Middleware
  ports via the aimiddleware CLI.
---

# AI Middleware Network Policy & OS Firewall

Use this skill when locking down a sovereign deployment, switching between online and air-gapped modes, or applying OS-native firewall rules.

## Core Commands

```bash
# Inspect current app-layer network policy
aimiddleware network --summary

# Switch connectivity mode (online | model-download-only | air-gapped)
aimiddleware network mode --set air-gapped --summary
aimiddleware network mode --set model-download-only --summary
aimiddleware network mode --set online --summary

# Inspect or apply OS-native firewall rules (ports 1919, 8000-8003, 8088)
aimiddleware firewall status --summary
aimiddleware firewall apply --mode air-gapped --dry-run
aimiddleware firewall apply --mode model-download-only --summary
aimiddleware firewall reset --dry-run
```

## Modes
- `air-gapped`: Total offline sovereign lockout; loopback `127.0.0.1` IPC only.
- `model-download-only`: Blocks external inbound traffic; allows HuggingFace & Ollama model downloads.
- `online`: External cloud providers, MCP endpoints, and local models allowed.
