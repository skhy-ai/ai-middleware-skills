# Spectral & Unit Conversion References

- **Hann Window & Coherent Gain**:
  - $w[n] = 0.5\left(1 - \cos\left(\frac{2\pi n}{N-1}\right)\right)$, coherent gain $A_c = \frac{1}{N}\sum_{n=0}^{N-1} w[n] \approx 0.5$, ENBW $= 1.5$ bins.
  - Peak sinusoidal amplitude recovery scales by $\frac{2}{N \cdot A_c}$.
  - **Source**: F. J. Harris, "On the use of windows for harmonic analysis with the discrete Fourier transform," *Proceedings of the IEEE*, Vol. 66, No. 1, pp. 51–83, Jan. 1978. DOI: `10.1109/PROC.1978.10837`.
- **Nyquist-Shannon Sampling Theorem**:
  - Aliasing-free upper frequency bound $f_{\text{Nyquist}} = f_s / 2$.
  - **Source**: C. E. Shannon, "Communication in the Presence of Noise," *Proceedings of the IRE*, Vol. 37, No. 1, pp. 10–21, Jan. 1949. DOI: `10.1109/JRPROC.1949.232969`.
- **SI Unit Definitions**: NIST SP 330 / BIPM SI Brochure (exact conversion factors: $1\ \text{ft} = 0.3048\ \text{m}$, $1\ \text{bar} = 10^5\ \text{Pa}$, $T(\text{K}) = T(^\circ\text{C}) + 273.15$).
