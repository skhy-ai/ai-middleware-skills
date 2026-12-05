#!/usr/bin/env python3
"""Stdlib-only orbital mechanics calculator (Hohmann transfer & orbital period)."""

from __future__ import annotations

import argparse
import json
import math

EARTH_MU_KM3_S2 = 398600.4418


def hohmann_transfer(r1_km: float, r2_km: float, mu: float = EARTH_MU_KM3_S2) -> dict[str, float]:
    """Compute Hohmann transfer delta-v (km/s) and half-period transfer time (s)."""
    if r1_km <= 0 or r2_km <= 0 or mu <= 0:
        raise ValueError("r1_km, r2_km, and mu must be positive")
    a_trans = 0.5 * (r1_km + r2_km)
    v1 = math.sqrt(mu / r1_km)
    v2 = math.sqrt(mu / r2_km)
    v_trans_1 = math.sqrt(mu * (2.0 / r1_km - 1.0 / a_trans))
    v_trans_2 = math.sqrt(mu * (2.0 / r2_km - 1.0 / a_trans))
    dv1 = abs(v_trans_1 - v1)
    dv2 = abs(v2 - v_trans_2)
    tof_s = math.pi * math.sqrt((a_trans ** 3) / mu)
    return {
        "r1_km": r1_km,
        "r2_km": r2_km,
        "dv1_km_s": round(dv1, 6),
        "dv2_km_s": round(dv2, 6),
        "total_dv_km_s": round(dv1 + dv2, 6),
        "transfer_time_s": round(tof_s, 3),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Orbital mechanics calculator.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_h = sub.add_parser("hohmann")
    p_h.add_argument("--r1-km", type=float, required=True)
    p_h.add_argument("--r2-km", type=float, required=True)
    p_h.add_argument("--mu", type=float, default=EARTH_MU_KM3_S2)
    args = parser.parse_args(argv)
    print(json.dumps(hohmann_transfer(args.r1_km, args.r2_km, args.mu), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
