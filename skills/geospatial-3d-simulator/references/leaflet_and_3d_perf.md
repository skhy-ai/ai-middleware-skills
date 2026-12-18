# Geospatial & 3D Simulator Engineering Playbook

## Leaflet & MapLibre Optimizations
- Set `preferCanvas: true` on `L.map(...)` for large vector/track overlays (>200 objects).
- Batch layer additions into a single `L.layerGroup` instead of mutating the map per entity.
- Clean up `map.remove()` and event listeners in React `useEffect` return hooks.

## Three.js / Globe Simulation Loops
- Use `InstancedMesh` for repeated drones, satellites, vehicles, or waypoints.
- Keep deterministic physics in a pure TS/JS module (`stepSimulation(state, dt)`) so it can be unit-tested in Node/Vitest without WebGL.
- Call `.dispose()` on geometries, materials, and textures on teardown or entity unload to avoid WebGL context loss.

## Multi-Entity Filter Bar Pattern
- Filter candidate rows before updating both the dropdown/list UI and 3D scene trajectories/markers:
  - Free-text search (`search`: matches ID, name, subsystem tag).
  - Categorical selects (`family`, `architecture`, `regime`).
  - Boolean constraint toggle (`feasibleOnly`).
- Always preserve the currently active selection if it remains in the filtered set; otherwise auto-select index `0` and trigger the detail + 3D preview refresh.

## Read-Only Embedded STL Preview Inset
- Fetch the entity's `.stl` asynchronously via `fetch(stlUrl)` with a generation token so rapid clicking cancels stale swaps cleanly.
- Parse both binary (`80-byte header + uint32 triCount + 50 bytes/tri`) and ASCII STL cleanly.
- If `fetch` fails (e.g., opened via `file://`, CORS restriction, or missing optional file), render a deterministic procedural wireframe/bounding shape fallback and show a visible status label (e.g., `Procedural preview (STL unavailable)`). Never leave an empty black canvas without explanation.
- Deep-link interactive editing, slicing, or STL download out to the dedicated `parametric-3d-cad-workbench` route with UTF-8 base64 `?params=` state.

## Browser Hygiene Checklist
- Include `<link rel="icon" href="data:,">` in `<head>` of standalone HTML viewers to prevent `/favicon.ico` 404 console errors.
- Constrain floating HUD/inspector sidebars with `max-height: calc(100vh - 38px); overflow-y: auto;` so bottom-bar controls or legends remain unobstructed.
- Vendor `three.min.js` (or `leaflet.js`) locally for air-gapped / PyInstaller / desktop-bundled viewers instead of relying on unpinned external CDNs.
