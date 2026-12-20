---
name: spatial-sensor-fusion
license: AGPL-3.0
description: >-
  Tool-agnostic edge computer vision and multi-sensor physical fusion (RF,
  acoustic, radar, EO/IR, LiDAR) workflow: coordinate-frame alignment,
  Kalman/JPDA track association, SAPIENT-style track validation, and real-time
  threat/object awareness.
---

# Spatial Vision & Multi-Sensor Fusion

## Overview

Guides multi-sensor track fusion across EO/IR (YOLO/RT-DETR), radar, RF direction-finding, and acoustic arrays with strict coordinate-frame and schema validation.

## Workflow

1. **Validate Track Payloads (Stdlib CLI)**:
   ```powershell
   python "<skill_dir>/scripts/track_schema_check.py" validate --file tracks.json
   ```
   Ensures every fused track includes `track_id`, UTC `timestamp`, valid `lat`/`lon` (or `enu_m`), `confidence` in `[0, 1]`, and `sensor_sources`.
2. **Coordinate & Time Synchronization**:
   - Align sensor clocks (PTP/NTP) before associating detections; account for latency skew in Kalman state prediction.
   - Normalize all detections into a common frame (`WGS84`, `ECI/ICRF`, or local `ENU`) before track-to-track fusion (see `references/sapient_and_kalman_fusion.md`).
3. **Space-ROS / GNC & HIL Telemetry Gate**:
   - Verify deterministic TF frame trees (`world -> base_link -> sensor_*`) with no cyclic transforms or uncalibrated static offsets before Hardware-in-the-Loop (HIL) runs.
   - Chain with **`scientific-orbital-mechanics`** for orbital state priors and **`scientific-signal-and-telemetry`** for IMU/accelerometer FFT vibration & sampling-rate checks.
4. **Optional AI Middleware Integration**:
   ```bash
   aimiddleware chat --skill spatial-sensor-fusion --prompt "Design Kalman track association across EO/IR and RF sensors"
   ```
