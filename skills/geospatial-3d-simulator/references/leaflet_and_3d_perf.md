# Leaflet & 3D Simulator Performance Playbook

## Leaflet Optimizations
- Set `preferCanvas: true` on `L.map(...)` for large vector/track overlays.
- Batch layer additions into a single `L.layerGroup` instead of mutating the map per entity.
- Clean up `map.remove()` and event listeners in React `useEffect` return hooks.

## Three.js / Isometric Simulation Loops
- Use `InstancedMesh` for repeated drones, waypoints, or modular airframe parts.
- Keep deterministic physics in a pure TS module (`stepSimulation(state, dt)`) so it can be unit-tested in Node/Vitest without WebGL.
