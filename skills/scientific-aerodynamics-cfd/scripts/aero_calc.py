#!/usr/bin/env python3
"""Stdlib-only compressible and rarefied flow regime calculator."""

from __future__ import annotations

import argparse
import json
import math

GAMMA_AIR = 1.4
R_AIR = 287.058


def flow_regime(velocity_m_s: float, temp_k: float, chord_m: float = 1.0, nu_m2_s: float = 1.46e-5) -> dict[str, float | str]:
    """Compute Mach number, Reynolds number, regime label, and isentropic ratios."""
    if temp_k <= 0 or chord_m <= 0 or nu_m2_s <= 0 or velocity_m_s < 0:
        raise ValueError("Invalid physical input")
    a = math.sqrt(GAMMA_AIR * R_AIR * temp_k)
    mach = velocity_m_s / a
    re = velocity_m_s * chord_m / nu_m2_s
    t_ratio = 1.0 + 0.5 * (GAMMA_AIR - 1.0) * (mach ** 2)
    p_ratio = t_ratio ** (GAMMA_AIR / (GAMMA_AIR - 1.0))

    if mach < 0.8:
        regime = "subsonic"
    elif mach <= 1.2:
        regime = "transonic"
    elif mach < 5.0:
        regime = "supersonic"
    else:
        regime = "hypersonic"

    return {
        "mach": round(mach, 4),
        "speed_of_sound_m_s": round(a, 3),
        "reynolds": round(re, 1),
        "regime": regime,
        "t0_over_t": round(t_ratio, 4),
        "p0_over_p": round(p_ratio, 4),
    }


def knudsen_regime(mean_free_path_m: float, char_length_m: float) -> dict[str, float | str]:
    """Classify continuum vs. rarefied/VLEO flow via Knudsen number (Kn = lambda / L)."""
    if mean_free_path_m <= 0 or char_length_m <= 0:
        raise ValueError("mean_free_path_m and char_length_m must be positive")
    kn = mean_free_path_m / char_length_m
    if kn < 0.001:
        regime = "continuum"
        solver = "Navier-Stokes (SU2 / OpenFOAM)"
    elif kn < 0.1:
        regime = "slip"
        solver = "Navier-Stokes with Maxwell/Smoluchowski slip BCs"
    elif kn <= 10.0:
        regime = "transitional"
        solver = "DSMC (SPARTA / dsmcFoam)"
    else:
        regime = "free-molecular"
        solver = "Free-Molecular / Test-Particle Monte Carlo (Sentaurus / ADBSat)"
    return {
        "mean_free_path_m": mean_free_path_m,
        "char_length_m": char_length_m,
        "knudsen": float(f"{kn:.4e}"),
        "rarefied_regime": regime,
        "recommended_solver": solver,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Aerodynamics & rarefied flow calculator.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_reg = sub.add_parser("regime")
    p_reg.add_argument("--velocity-m-s", type=float, required=True)
    p_reg.add_argument("--temp-k", type=float, default=288.15)
    p_reg.add_argument("--chord-m", type=float, default=1.0)

    p_kn = sub.add_parser("knudsen")
    p_kn.add_argument("--mean-free-path-m", type=float, required=True)
    p_kn.add_argument("--char-length-m", type=float, required=True)

    args = parser.parse_args(argv)
    if args.cmd == "regime":
        res = flow_regime(args.velocity_m_s, args.temp_k, args.chord_m)
    else:
        res = knudsen_regime(args.mean_free_path_m, args.char_length_m)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
