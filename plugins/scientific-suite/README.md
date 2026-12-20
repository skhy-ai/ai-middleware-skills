# Scientific Suite Plugin

Bundles and chains deterministic scientific & engineering skills without duplicating logic across domains:

1. **Astrodynamics & VLEO Propulsion**: `scientific-orbital-mechanics` (`hohmann`, `vleo-budget`) -> chains `scientific-aerodynamics-cfd` (`knudsen`), `parametric-3d-cad-workbench`, and `geospatial-3d-simulator`.
2. **Aerodynamics & Rarefied Gas / CFD**: `scientific-aerodynamics-cfd` (`regime`, `knudsen`) -> classifies Continuum vs. Slip vs. DSMC/Free-Molecular regimes.
3. **Signal & Telemetry Diagnostics**: `scientific-signal-and-telemetry` (`fft-peaks`, `convert-units`) -> Nyquist-validated spectral analysis and dimensional unit checks.
4. **GNC / Space-ROS & Sensor Fusion**: `spatial-sensor-fusion` -> TF frame-tree, PTP/NTP sync, and Kalman/SAPIENT track validation.
5. **Geospatial & Tradeoff Engineering**: `geospatial-3d-simulator` + `constraint-gated-decision-brief` -> site/candidate filtering and physical feasibility gates.
6. **Life Sciences & Literature**: `scientific-drug-discovery` + `scientific-deep-research`.
