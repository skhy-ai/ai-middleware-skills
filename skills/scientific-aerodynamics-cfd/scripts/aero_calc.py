#!/usr/bin/env python3
"""Stdlib-only compressible flow regime and isentropic ratio calculator."""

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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Aerodynamics flow regime calculator.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_reg = sub.add_parser("regime")
    p_reg.add_argument("--velocity-m-s", type=float, required=True)
    p_reg.add_argument("--temp-k", type=float, default=288.15)
    p_reg.add_argument("--chord-m", type=float, default=1.0)
    args = parser.parse_args(argv)
    print(json.dumps(flow_regime(args.velocity_m_s, args.temp_k, args.chord_m), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
