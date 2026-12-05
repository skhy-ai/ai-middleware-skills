---
name: scientific-orbital-mechanics
license: AGPL-3.0
description: >-
  Tool-agnostic astrodynamics and orbital mechanics workflow: Hohmann and
  bi-elliptic transfer delta-v budgeting, vis-viva calculations, two-body/J2
  propagation (Poliastro/Astropy/Orekit), and satellite pass analysis.
---

# Scientific Orbital Mechanics & Astrodynamics

## Overview

Provides deterministic orbital calculations, transfer $\Delta v$ budgeting, and propagation workflows usable in any Python aerospace project.

## Workflow

1. **Deterministic Transfer & Period Check (Stdlib CLI)**:
   ```powershell
   python "<skill_dir>/scripts/orbit_calc.py" hohmann --r1-km 6778 --r2-km 42164
   ```
   Computes $\Delta v_1$, $\Delta v_2$, total $\Delta v$, and transfer time (Earth $\mu = 398600.4418\ \text{km}^3/\text{s}^2$ by default, override with `--mu`).
2. **High-Fidelity Propagation**:
   - Use `poliastro` / `astropy` or `orekit` for J2 nodal precession, atmospheric drag (NRLMSISE-00), and TLE/SGP4 ground-track windows.
   - Verify reference frame consistency (`GCRS`/`ICRF` vs `ITRS`/`TEME`) and units (`km` vs `m`) before integrating (see `references/astrodynamics_formulas.md`).
3. **Optional AI Middleware Integration**:
   ```bash
   aimiddleware chat --skill scientific-orbital-mechanics --prompt "Compute Hohmann transfer delta-v from 400km LEO to GEO"
   ```
