---
name: scientific-aerodynamics-cfd
license: AGPL-3.0
description: >-
  Tool-agnostic aerodynamics, rarefied gas, and CFD workflow: compressible flow
  regime checks (Mach, Reynolds, isentropic relations), Knudsen number rarefied
  classification (continuum vs. slip vs. DSMC/free-molecular), lift/drag polar
  sweeps, and SU2 or OpenFOAM solver convergence verification.
---

# Scientific Aerodynamics & CFD

## Overview

Provides deterministic compressible and rarefied flow-regime checks plus structured CFD/DSMC solver workflows usable across SU2, OpenFOAM, SPARTA, XFOIL, or custom Python aerodynamic models.

## Chained Skills

- **`scientific-orbital-mechanics`**: Supply VLEO altitude, orbital velocity, and atmospheric density (`vleo-budget`) before sizing intake/body drag.
- **`parametric-3d-cad-workbench`**: Generate watertight STL meshes for CFD/DSMC intake and body geometry.
- **`scientific-signal-and-telemetry`**: Verify force-coefficient residual convergence and spectral oscillations.

## Workflow

1. **Verify Continuum / Rarefied Flow Regime (Stdlib CLI)**:
   ```powershell
   python "<skill_dir>/scripts/aero_client.py" regime --velocity-m-s 250 --temp-k 250 --chord-m 1.2
   python "<skill_dir>/scripts/aero_client.py" knudsen --mean-free-path-m 120.0 --char-length-m 0.5
   ```
   Reports Mach number, speed of sound, isentropic $P_0/P$ and $T_0/T$, or Knudsen number (`continuum`, `slip`, `transitional`, `free-molecular`) and recommended solver family.
2. **CFD / DSMC Solver & Polar Sweep Gate**:
   - For continuum CFD: check $y^+$ target (`y+ ~ 1` for resolved boundary layer SST/SA, `30-300` for wall functions), residual drop ($\ge 4$ orders of magnitude), and $C_L$/$C_D$ convergence (see `references/compressible_flow_and_su2.md`).
   - For rarefied DSMC (`Kn >= 0.1`): verify cell size $\Delta x < \lambda$ (mean free path) and sufficient simulator particles per cell ($\ge 20$).
3. **Optional AI Middleware Integration**:
   ```bash
   aimiddleware chat --skill scientific-aerodynamics-cfd --prompt "Check transonic drag-divergence Mach for NACA 0012"
   ```
