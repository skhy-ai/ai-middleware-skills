---
name: aimiddleware-setup-and-tiers
license: AGPL-3.0
description: >-
  Detect local hardware tiers (tier0-cpu through tier5-6-datacenter), manage
  persistent daemons with automatic port shifting, toggle CPU-only OpenVINO
  auto-conversion, inspect Vidur/DataS/DataC/Orchestrator health and model
  healthchecks, and configure hyperscaler CLIs.
---

# AI Middleware Setup, Hardware Tiers & Daemons

## Overview

Configures and troubleshoots local AI Middleware deployments across hardware tiers, persistent background daemons, OpenVINO CPU optimization, and model healthchecks.

## Workflow

1. **Inspect Hardware Tier & Daemon Status**:
   ```bash
   aimiddleware status
   aimiddleware tiers detect
   aimiddleware model-health
   ```
2. **Manage Persistent Daemons & Port Shifting**:
   - Daemons (`vidur`, `datas`, `datac`, `orchestrator`) persist state in `.aimiddleware_daemons.json` and automatically shift ports if defaults are occupied.
   - Use `aimiddleware start` / `aimiddleware stop` rather than killing processes manually.
3. **CPU-Only OpenVINO Auto-Conversion**:
   - On `tier0-cpu`, enable OpenVINO IR conversion so local models run without a discrete GPU.
4. **Cloud & Hyperscaler CLIs**:
   - Configure AWS/Azure/GCP/DigitalOcean/Doubleword adapters via `aimiddleware cloud setup`.
   - See `references/tiers_and_daemons.md` for tier matrix and recovery steps.
