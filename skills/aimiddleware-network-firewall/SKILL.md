---
name: aimiddleware-network-firewall
license: AGPL-3.0
description: >-
  Switch Vidur connectivity modes (air-gapped, model-download-only, online),
  enforce least-privilege OS-native firewall rules across AI Middleware ports,
  and audit outbound egress endpoints.
---

# AI Middleware Network & Firewall

## Overview

Controls outbound network posture and OS-native firewall rules (`netsh` on Windows, `pfctl`/`socketfilterfw` on macOS, `ufw` on Linux) for AI Middleware services.

## Workflow

1. **Inspect Current Connectivity Mode**:
   ```bash
   aimiddleware network status
   ```
2. **Switch Modes Safely**:
   - `air-gapped`: Blocks all external egress; only loopback (`127.0.0.1`) IPC allowed.
   - `model-download-only`: Allows temporary HTTPS egress to model registries (`huggingface.co`, `ollama.com`), then reverts.
   - `online`: Allows configured cloud/MCP/API endpoints.
   ```bash
   aimiddleware network mode air-gapped
   aimiddleware network mode model-download-only
   aimiddleware network mode online
   ```
3. **Apply & Verify OS Firewall Rules**:
   - Bind local services to `127.0.0.1` unless LAN exposure is explicitly required (see `references/connectivity_modes.md`).
