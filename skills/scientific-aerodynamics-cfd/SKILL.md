---
name: scientific-aerodynamics-cfd
description: >-
  Aerodynamics and CFD optimization workflows (lift/drag polars, Mach regimes,
  mesh/solver setup) via AI Middleware and SU2.
---

# Scientific Aerodynamics & CFD Optimization

Use this skill for aerodynamic coefficient estimation, compressible flow regime checks, and SU2 solver configuration inside AI Middleware pipelines.

## AI Middleware Integration

```bash
aimiddleware chat --skill scientific-aerodynamics-cfd --prompt "Configure subsonic airfoil polar sweep at Re=3e6"
```

## Capabilities
- Lift/drag polar sweep configuration (`CL`, `CD`, `CM`)
- Mach & Reynolds number regime validation
- Adjoint shape optimization setup for SU2
