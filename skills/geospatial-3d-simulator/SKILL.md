---
name: geospatial-3d-simulator
license: AGPL-3.0
description: >-
  Architecture, UI hygiene, and validation workflow for multi-entity 2D/3D
  geospatial maps (Leaflet/MapLibre) and 3D globe/orbital/fleet telemetry
  simulators (Three.js). Covers entity filter bars, lightweight read-only STL
  preview insets, HUD viewport clearance, zero-404 favicons, and offline vendor
  checks.
---

# Geospatial & 3D Simulator Engineering

## Overview

Captures proven patterns and automated static validation for high-frequency multi-entity spatial rendering, 3D globe/orbital/telemetry loops, multi-criteria candidate filter bars, and read-only CAD preview insets in browser simulators.

## Dependencies

- **`parametric-3d-cad-workbench`** *(optional — deep-link target)*: Use when users click through from a spatial viewer's read-only 3D preview inset to edit geometry parameters, inspect cutaways, or export STL/JSON models.
- **`constraint-gated-decision-brief`** *(optional — site/candidate gating)*: Use for subsurface/geothermal/hydrogen site-suitability scoring, resource-envelope feasibility gates, and executive tradeoff briefs.
- **`scientific-signal-and-telemetry`** *(optional — unit & telemetry hygiene)*: Use to verify SI/imperial unit consistency and sensor/spectral telemetry before plotting.
- **`browser-testing-with-devtools`** *(optional)*: Use for runtime WebGL context, 60 fps frame-time profiling, and console-clean verification.

## Quick Start

```bash
# Audit an offline or hybrid spatial simulator HTML viewer
uv run --no-project scripts/geospatial_client.py audit-html --html ./tools/globe-viewer/globe-viewer.html --offline --output ./audit_viewer.json

# Verify filter bar DOM bindings cover all required dataset keys
uv run --no-project scripts/geospatial_client.py check-filters --html ./tools/globe-viewer/globe-viewer.html --fields search,family,feasibleOnly --output ./audit_filters.json
```

## Utility Scripts

- `scripts/geospatial_client.py audit-html --html <file> [--offline] --output <report.json>`: Checks for missing `<link rel="icon" href="data:,">`, unvendored remote CDN `<script>`/`<link>` URLs (when `--offline` is set), unguarded `100vh` side-HUD sizing that can collide with bottom legends/hints, and missing WebGL/map disposal hooks. Exits `1` on errors.
- `scripts/geospatial_client.py check-filters --html <file> --fields <comma-list> --output <report.json>`: Verifies every requested entity filter field has a matching DOM element `id` or `data-filter` binding and change/input listener pattern. Exits `1` on missing bindings.

## Workflow

1. **Map & Viewport Performance (Leaflet / MapLibre / Three.js)**:
   - Default to Canvas renderer (`preferCanvas: true`) for >200 markers/polylines; cull off-screen entities or use `InstancedMesh` for repeated platforms/waypoints.
   - Keep telemetry animation state in mutable refs / pure `stepSimulation(state, dt)` modules rather than 60 Hz React `setState`.
2. **Multi-Entity Filter Bar & HUD Ergonomics**:
   - Combine text search, categorical dropdowns (e.g. hardware/system family, mission tier), and a feasibility toggle (`Feasible only`) driving unified entity visibility + selector repopulation.
   - Keep floating side panels bounded with `max-height: calc(100vh - 38px)` (never bare `100vh`) so bottom status/camera hints stay clickable.
   - Include `<link rel="icon" href="data:,">` so standalone viewer pages emit zero `/favicon.ico` 404 console errors.
3. **Read-Only STL Preview Inset (No Editor Duplication)**:
   - When an entity is selected in a spatial viewer, embed a compact read-only Three.js STL preview box that fetches `.stl` over HTTP, renders shaded preview geometry + wireframe bounds, falls back cleanly to a labeled procedural bounding box if offline/`file://` blocks `fetch`, and deep-links with `?params=` to a **`parametric-3d-cad-workbench`** page for editing/export.
4. **Verify**:
   - Run `geospatial_client.py` (`audit-html` + `check-filters`) and verify <16.6 ms frame times and zero console/network errors (see `references/leaflet_and_3d_perf.md`).

## Common Mistakes

- Letting side HUDs use `height: 100vh` or `max-height: calc(100vh - 16px)` right over fixed bottom camera/shortcut bars.
- Omitting `<link rel="icon" href="data:,">`, causing strict browser DOM audits to fail on `/favicon.ico` 404s.
- Reimplementing parameter sliders, cutaways, or STL exporters inside a multi-entity map viewer instead of linking out to `parametric-3d-cad-workbench`.
