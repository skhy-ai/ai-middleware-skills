---
name: scientific-aerodynamics-cfd
license: AGPL-3.0
description: >-
  Tool-agnostic aerodynamics and CFD workflow: compressible flow regime checks
  (Mach, Reynolds, isentropic relations), lift/drag polar sweeps, and SU2 or
  OpenFOAM solver convergence verification.
---

# Scientific Aerodynamics & CFD

## Overview

Provides deterministic flow-regime checks and structured CFD solver workflows usable across SU2, OpenFOAM, XFOIL, or custom Python aerodynamic models.

## Workflow

1. **Verify Flow Regime & Isentropic Properties (Stdlib CLI)**:
   ```powershell
   python "<skill_dir>/scripts/aero_calc.py" regime --velocity-m-s 250 --temp-k 250 --chord-m 1.2
   ```
   Reports Mach number, speed of sound, flow regime (`subsonic`, `transonic`, `supersonic`, `hypersonic`), and isentropic $P_0/P$ and $T_0/T$.
2. **CFD Solver & Polar Sweep Gate**:
   - Check $y^+$ target for turbulence model (`y+ ~ 1` for resolved boundary layer SST/SA, `30-300` for wall functions).
   - Verify residual drop ($\ge 4$ orders of magnitude) and force-coefficient ($C_L$, $C_D$) convergence before accepting polar points (see `references/compressible_flow_and_su2.md`).
3. **Optional AI Middleware Integration**:
   ```bash
   aimiddleware chat --skill scientific-aerodynamics-cfd --prompt "Check transonic drag-divergence Mach for NACA 0012"
   ```
