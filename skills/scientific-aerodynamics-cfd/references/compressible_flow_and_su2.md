# Compressible Flow & CFD Reference

- **Flow Regimes**: Subsonic ($M < 0.8$), Transonic ($0.8 \le M \le 1.2$), Supersonic ($1.2 < M < 5.0$), Hypersonic ($M \ge 5.0$).
- **Isentropic Relations ($\gamma = 1.4$)**:
  - $T_0/T = 1 + \frac{\gamma - 1}{2} M^2$
  - $P_0/P = (T_0/T)^{\gamma / (\gamma - 1)}$
- **SU2 / OpenFOAM Checklist**: Confirm reference area/chord/span match config, verify far-field boundary distance ($\ge 20c$), and inspect grid-independence across at least 2 mesh densities.
