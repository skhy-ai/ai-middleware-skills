---
name: parametric-3d-cad-workbench
license: AGPL-3.0
description: >-
  Build and audit domain-agnostic parametric 3D CAD web workbenches using
  offline-vendored Three.js: interactive geometry sliders, cutaway/clay/wireframe
  modes, client-side binary/ASCII STL and JSON export (excluding animated
  overlays), base64 ?params= URL hydration, live 0-D engineering telemetry HUD,
  optional mesh field gradients, and path-safe static serving.
---

# Parametric 3D CAD Web Workbench

## Overview

Packages a domain-agnostic pattern for single-object interactive 3D CAD configurators and physics workbenches (drones, robotic actuators, enclosures, medical devices, propulsion hardware, antennas) that run air-gapped in Chromium/WebView or FastAPI static sidecars and export fabrication-ready `.stl` meshes cleanly.

## Dependencies

- **`geospatial-3d-simulator`** *(optional)*: Use when placing exported assemblies into multi-entity world maps, globes, or spatial fleet tracks.
- **`frontend-ui-engineering`** *(optional)*: Use for responsive control accessibility and keyboard ergonomics on complex multi-panel workbenches.

## Quick Start

```bash
# 1. Scaffold a parametric CAD workbench HTML shell from a JSON parameter schema
uv run --no-project scripts/cad_workbench.py scaffold --out-dir ./tools/my-cad --title "Enclosure Studio" --schema ./schema.json --output ./cad_manifest.json

# 2. Inspect a generated or exported binary/ASCII STL mesh
uv run --no-project scripts/cad_workbench.py inspect-stl --stl ./model.stl --output ./stl_metrics.json

# 3. Encode / decode shareable base64 ?params= URL tokens
uv run --no-project scripts/cad_workbench.py encode-params --params ./preset.json --output ./url_token.json
uv run --no-project scripts/cad_workbench.py decode-params --token "eyJsZW5ndGgiOjF9" --output ./decoded.json
```

## Utility Scripts

- `scripts/cad_workbench.py scaffold --out-dir <dir> --title <str> --schema <params.json> --output <manifest.json>`: Generates a domain-agnostic HTML workbench shell (`index.html`) wired to local vendored `three.min.js`, spherical orbit/pan/zoom controls, `cadGroup` vs `fxGroup` export separation, `?params=` hydration, and binary STL export. Rejects traversal paths and malformed schemas (`exit 1`).
- `scripts/cad_workbench.py inspect-stl --stl <file.stl> --output <metrics.json>`: Auto-detects ASCII vs Binary STL, verifies triangle byte count and finite coordinates, and reports triangle count, bounding box (`min`/`max`/`size`), total surface area, signed volume, and degenerate zero-area triangle count (`exit 1` on corrupt/empty STL).
- `scripts/cad_workbench.py encode-params --params <values.json> --output <token.json>` & `decode-params --token <b64> --output <values.json>`: Round-trips UTF-8 JSON parameter state into URL-safe base64 `?params=` payloads and verifies payload length stays safely under browser URL limits (`<= 2048` chars).

## Workflow

1. **Vendor 3D Dependencies Offline**: Serve `three.min.js` from the local asset directory alongside the workbench HTML and include `<link rel="icon" href="data:,">`. Never depend on runtime internet CDNs inside desktop sidecars.
2. **Separate Physical Mesh (`cadGroup`) from Animated Overlays (`fxGroup`)**: Keep animated flows, sensor cones, exhaust plumes, or force vectors in a dedicated `fxGroup` excluded from STL serialization so exported meshes never contain frozen particle sprites.
3. **Hydrate via `?params=` & Live 0-D Telemetry HUD**: Encode presets/parameters in UTF-8 base64 URL parameters so desktop apps, CLI reports, or spatial viewers can open exact CAD states with one click. Show a visible inline warning banner and fall back to safe schema defaults if `?params=` fails to decode.
4. **Harden Static Serving**: When serving workbenches from Python/FastAPI/Node routes, reject null bytes (`\x00`) and enforce `.resolve().is_relative_to(ASSET_ROOT)` containment returning HTTP `400`/`404` on traversal attempts (see `references/cad_workbench_patterns.md`).

## Common Mistakes

- Exporting the entire Three.js `scene` to STL instead of only `cadGroup`, baking animated flow particles, helper axes, or bounding boxes into fabricated `.stl` files.
- Using raw `atob(q)` / `btoa(JSON.stringify(p))` on Unicode labels (crashes `DOMException` on non-Latin-1 characters — always wrap with `TextEncoder` / `TextDecoder` UTF-8 helpers).
- Resolving `/cad-assets/{file_path:path}` without `.resolve().is_relative_to()` + `\x00` guards.
