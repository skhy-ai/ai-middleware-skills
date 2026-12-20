# Compressible & Rarefied Flow Reference

- **Continuum Mach Regimes**: Subsonic ($M < 0.8$), Transonic ($0.8 \le M \le 1.2$), Supersonic ($1.2 < M < 5.0$), Hypersonic ($M \ge 5.0$).
- **Isentropic Relations ($\gamma = 1.4$, calorically perfect air)**:
  - $T_0/T = 1 + \frac{\gamma - 1}{2} M^2$
  - $P_0/P = (T_0/T)^{\gamma / (\gamma - 1)}$
  - **Source**: J. D. Anderson, *Modern Compressible Flow: With Historical Perspective*, 3rd ed. (McGraw-Hill); Ames Research Staff, NACA Report 1135 (*Equations, Tables, and Charts for Compressible Flow*, 1953).
- **Knudsen Number & Rarefied Gas Regimes ($Kn = \lambda / L$)**:
  - Continuum ($Kn < 0.001$): Navier-Stokes with no-slip BCs (`SU2` / `OpenFOAM`).
  - Slip ($0.001 \le Kn < 0.1$): Navier-Stokes with Maxwell velocity-slip & Smoluchowski temperature-jump BCs.
  - Transitional ($0.1 \le Kn \le 10$): Boltzmann / DSMC (`SPARTA` / `dsmcFoam+`).
  - Free-Molecular ($Kn > 10$): Collisionless / Test-Particle Monte Carlo.
  - **Sources**: H.-S. Tsien, "Superaerodynamics, Mechanics of Rarefied Gases," *Journal of the Aeronautical Sciences*, Vol. 13, No. 12, pp. 653–664, Dec. 1946, DOI: `10.2514/8.11476`; G. A. Bird, *Molecular Gas Dynamics and the Direct Simulation of Gas Flows* (Oxford University Press, 1994).
- **SU2 / OpenFOAM Checklist**: Confirm reference area/chord/span match config, verify far-field boundary distance ($\ge 20c$), and inspect grid-independence across at least 2 mesh densities.
