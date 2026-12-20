# Astrodynamics & VLEO Reference

- **Earth Constants (WGS 84)**: $\mu = 398600.4418\ \text{km}^3/\text{s}^2$, $R_\oplus = 6378.137\ \text{km}$ (NGA Standardization Document `NGA.STND.0036_1.0.0_WGS84`).
- **Vis-Viva Equation**: $v = \sqrt{\mu \left(\frac{2}{r} - \frac{1}{a}\right)}$; **Orbital Period**: $T = 2\pi \sqrt{\frac{a^3}{\mu}}$; **Hohmann Transfer**: $\Delta v_1 = \left|\sqrt{\mu\left(\frac{2}{r_1}-\frac{1}{a_t}\right)} - \sqrt{\frac{\mu}{r_1}}\right|$, $t_{\text{TOF}} = \pi\sqrt{\frac{a_t^3}{\mu}}$.
  - **Source**: D. A. Vallado, *Fundamentals of Astrodynamics and Applications*, 4th ed. (Microcosm Press / Springer), Ch. 1 & Ch. 6.
- **VLEO Exponential Atmosphere & ABEP Drag Closure**:
  - $\rho(h) = \rho_0 \exp\left(-\frac{h - h_0}{H}\right)$ using Vallado Table 8-4 bands (150–400 km, U.S. Standard Atmosphere 1976).
  - Aerodynamic drag: $F_D = \frac{1}{2} \rho v^2 C_D A_{\text{ref}}$; ABEP intake mass flow: $\dot{m}_{\text{in}} = \rho v A_{\text{in}}$.
  - **Sources**: N. H. Crisp et al., "The benefits of very low earth orbit for earth observation missions," *Progress in Aerospace Sciences*, 117 (2020), DOI: `10.1016/j.paerosci.2020.100619`; F. Romano et al., "System analysis and test-bed for an atmosphere-breathing electric propulsion system using an inductive plasma thruster," *Acta Astronautica*, 147 (2018), DOI: `10.1016/j.actaastro.2018.03.031`.
- **Common Pitfalls**: Mixing altitude with orbital radius ($r = R_\oplus + h$), mixing TLE `TEME` frame with `GCRS`, and omitting J2 secular drift for SSO/LEO constellations.
