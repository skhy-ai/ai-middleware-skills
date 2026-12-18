# Parametric 3D CAD Workbench Patterns

## 1. Scene Hierarchy: Physical Mesh vs Animated FX
Organize the Three.js scene into explicit root groups:
- `cadGroup`: Solid parametric geometry intended for inspection and `.stl` export. Toggle `material.wireframe` or clay override material strictly inside `cadGroup`.
- `fxGroup`: Animated streamlines, thermal/plasma particle plumes, dimension callouts, or clipping planes. **Never traverse `fxGroup` during STL serialization.**
- Cutaway mode: Enable `renderer.localClippingEnabled = true` and apply a `THREE.Plane` exclusively to `cadGroup` materials so users can inspect internal assemblies without altering exported geometry.

## 2. Client-Side Binary STL Serializer
Export compact 80-byte-header Binary STL directly in the browser without round-tripping to the server:
1. Traverse `cadGroup` visible meshes, compute world transforms, and handle both indexed (`geometry.index !== null`) and non-indexed `BufferGeometry`.
2. Allocate `DataView(84 + totalTriangles * 50)` in little-endian (`setFloat32(..., true)`).
3. Compute face normals cleanly via cross product `(vB - vA) x (vC - vA)` normalized, falling back to `(0, 0, 1)` on degenerate slivers.
4. Trigger download via `Blob` (`model/stl`) + `URL.revokeObjectURL(...)` immediately after click.

## 3. UTF-8 Safe URL `?params=` Hydration
Browsers reject non-Latin-1 code points in raw `btoa`/`atob`:
```js
function encodeParamsToken(obj) {
  const bytes = new TextEncoder().encode(JSON.stringify(obj));
  let bin = "";
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function decodeParamsToken(token) {
  const norm = token.replace(/-/g, "+").replace(/_/g, "/");
  const bin = atob(norm);
  const bytes = Uint8Array.from(bin, (c) => c.charCodeAt(0));
  return JSON.parse(new TextDecoder().decode(bytes));
}
```
If URL decoding or schema range clamping throws, show a visible warning banner in the HUD and initialize from schema defaults (never render a blank WebGL canvas).

## 4. Scalar Field Heatmap Overlay on STL Meshes
When mapping solver fields (temperature, pressure, ion flux, stress) onto loaded `.stl` triangles:
- Normalize scalar values `[v_min, v_max]` cleanly (guard `span <= 1e-12`).
- Map normalized `t in [0, 1]` through a perceptually uniform colormap ramp (deep blue -> cyan -> amber -> red) onto per-triangle face colors (`vertexColors: true`) or painter-sorted 2D projected polygons.
- Keep `stlTriangleCount > 0` checked before drawing wireframe/shaded fallbacks; render explicit field legend min/max ticks beside the colorbar.

## 5. Path-Traversal-Safe Static Serving (FastAPI / Python)
```python
def resolve_safe_asset(asset_root: Path, rel_path: str) -> Path:
    if "\x00" in rel_path or rel_path.startswith(("/", "\\")):
        raise ValueError("Invalid asset path")
    candidate = (asset_root / rel_path).resolve()
    root_resolved = asset_root.resolve()
    if not candidate.is_relative_to(root_resolved) or not candidate.is_file():
        raise FileNotFoundError(rel_path)
    return candidate
```
Never trust raw URL path segments with `.replace("..", "")`; always verify canonical `.resolve().is_relative_to(root)`.
