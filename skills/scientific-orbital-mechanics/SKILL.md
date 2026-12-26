---
name: scientific-orbital-mechanics
license: AGPL-3.0
description: >-
  Tool-agnostic astrodynamics and orbital mechanics workflow: Hohmann and
  bi-elliptic transfer delta-v budgeting, VLEO drag vs. ABEP/electric thrust
  closure, vis-viva calculations, two-body/J2 propagation (Poliastro/Astropy/Orekit),
  and satellite pass analysis.
---

# Scientific Orbital Mechanics & Astrodynamics

## Overview

Provides deterministic orbital calculations, transfer $\Delta v$ budgeting, VLEO drag-vs-propulsion closure, and propagation workflows usable in any Python aerospace project.

## Chained Skills

- **`scientific-aerodynamics-cfd`**: Check Knudsen rarefied-flow regime (`knudsen`) and intake/body drag coefficients for VLEO (<450 km) vehicles.
- **`parametric-3d-cad-workbench`**: Edit and export spacecraft/intake STL geometry.
- **`geospatial-3d-simulator`**: Visualize 3D orbital tracks, ground passes, and fleet telemetry.
- **`constraint-gated-decision-brief`**: Gate propulsion/orbit candidates against physical power, mass, and thermal margins.

## Workflow

1. **Deterministic Transfer & VLEO Closure (Stdlib CLI)**:
   ```powershell
   python "<skill_dir>/scripts/orbit_client.py" hohmann --r1-km 6778 --r2-km 42164
   python "<skill_dir>/scripts/orbit_client.py" vleo-budget --alt-km 220 --area-m2 0.25 --cd 2.2 --thrust-mn 4.0 --intake-area-m2 0.12
   ```
   Computes $\Delta v_1$, $\Delta v_2$, transfer time, or VLEO atmospheric density, drag (mN), intake mass-flow (mg/s), and thrust-to-drag closure margin.
2. **High-Fidelity Propagation**:
   - Use `poliastro` / `astropy` or `orekit` for J2 nodal precession, atmospheric drag (NRLMSISE-00), and TLE/SGP4 ground-track windows.
   - Verify reference frame consistency (`GCRS`/`ICRF` vs `ITRS`/`TEME`) and units (`km` vs `m`) before integrating (see `references/astrodynamics_formulas.md`).
3. **Optional AI Middleware Integration**:
   ```bash
   aimiddleware chat --skill scientific-orbital-mechanics --prompt "Compute Hohmann transfer delta-v from 400km LEO to GEO"
   ```
