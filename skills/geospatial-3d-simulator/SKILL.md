---
name: geospatial-3d-simulator
license: AGPL-3.0
description: >-
  Architecture and performance playbook for interactive 2D/3D geospatial maps
  (Leaflet) and engineering/CAD/UTM simulators (Three.js, isometric stacking,
  real-time telemetry loops). Prevents frame drops, marker lag, and memory leaks.
---

# Geospatial & 3D Simulator Engineering

## Overview

Captures proven patterns for high-frequency map rendering, isometric/3D component stacking, and deterministic simulation loops in browser-based engineering and UTM/drone/CAD simulators.

## Workflow

1. **Map & Viewport Performance (Leaflet / MapLibre)**:
   - Default to Canvas renderer (`preferCanvas: true`) when rendering >200 markers/polylines.
   - Cluster dense markers, cull off-screen entities by `map.getBounds()`, and debounce pan/zoom recomputations.
2. **3D / Isometric Stacking & CAD Views**:
   - Separate simulation physics/state (`requestAnimationFrame` or fixed-timestep worker) from React render state—never `setState` at 60 Hz for raw coordinates; update Three.js/Canvas refs directly.
   - Dispose geometries, materials, and textures on unmount to prevent WebGL context loss.
3. **Verify**:
   - Profile frame times (<16.6 ms for 60 fps) and heap growth across 60s of simulated pan/zoom/ticking (see `references/leaflet_and_3d_perf.md`).
