---
name: aimiddleware-setup-and-tiers
description: >-
  Detect hardware tiers, toggle CPU-only OpenVINO auto-conversion, inspect
  system telemetry and microservice health, and configure hyperscaler CLIs via
  the aimiddleware CLI.
---

# AI Middleware Setup, Hardware Tiers & Telemetry

Use this skill when onboarding a machine, checking microservice health, tuning CPU/GPU tiers, or configuring cloud CLIs with `aimiddleware`.

## Core Commands

```bash
# Inspect CPU, RAM, dynamic VRAM pool, and Vidur/DataS/DataC/Orchestrator health
aimiddleware status

# Detect local hardware tier and recommended installer bundle
aimiddleware tier-detect --summary
aimiddleware tier-detect

# Toggle CPU-only OpenVINO auto-conversion
aimiddleware openvino
aimiddleware openvino --enable
aimiddleware openvino --disable

# Check or configure hyperscaler/infra CLIs (aws, gcp, azure, do, terraform, tailscale)
aimiddleware cloud-cli status
aimiddleware cloud-cli prefs --providers aws,terraform --bundle core --summary
aimiddleware cloud-cli install --providers aws --dry-run
```

## Workflow
1. Run `aimiddleware tier-detect --summary` to verify the host hardware tier before starting heavy models.
2. Run `aimiddleware status` to confirm ports `8000` (Vidur), `8001` (DataS), `8002` (DataC), and `8003` (Orchestrator) are online.
3. For CPU-only hosts, enable OpenVINO conversion with `aimiddleware openvino --enable`.
