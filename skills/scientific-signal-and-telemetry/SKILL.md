---
name: scientific-signal-and-telemetry
license: AGPL-3.0
description: >-
  Tool-agnostic signal processing, vibration FFT diagnostics, Nyquist/aliasing
  verification, and deterministic SI/aerospace unit conversion workflow for
  experimental telemetry, IMU/accelerometer streams, and HIL runs.
---

# Scientific Signal Processing & Telemetry Diagnostics

## Overview

Provides deterministic spectral FFT peak/SNR analysis, Nyquist aliasing checks, and strict dimensional unit conversions without hallucinated arithmetic or external dependencies.

## Chained Skills

- **`spatial-sensor-fusion`**: Validate fused IMU/RF/EO-IR track timestamps and sensor health.
- **`scientific-aerodynamics-cfd`**: Analyze unsteady force-coefficient ($C_L$/$C_D$) oscillations and solver convergence telemetry.
- **`scientific-orbital-mechanics`**: Verify orbital velocity, force (`mN` <-> `N`), and pressure (`Pa` <-> `bar`) units before budgeting.

## Workflow

1. **Spectral Vibration & Nyquist Check (Stdlib CLI)**:
   ```powershell
   python "<skill_dir>/scripts/signal_client.py" fft-peaks --file accel_samples.json --sample-rate-hz 200 --top-k 3
   ```
   Applies Hann windowing, computes dominant peak frequencies and SNR (dB), and rejects target frequencies above the Nyquist limit ($f_s / 2$).
2. **Deterministic Unit Conversion**:
   ```powershell
   python "<skill_dir>/scripts/signal_client.py" convert-units --value 7.75 --from km/s --to m/s
   ```
   Rejects dimensionally incompatible conversions (e.g., `km` -> `bar`).
3. **Optional AI Middleware Integration**:
   ```bash
   aimiddleware chat --skill scientific-signal-and-telemetry --prompt "Inspect 200 Hz accelerometer telemetry for 50 Hz structural resonance"
   ```
