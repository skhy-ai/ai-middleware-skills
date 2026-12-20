#!/usr/bin/env python3
"""Stdlib-only orbital mechanics & VLEO drag/propulsion closure calculator."""

from __future__ import annotations

import argparse
import json
import math

EARTH_MU_KM3_S2 = 398600.4418
EARTH_RADIUS_KM = 6378.137

# Piecewise exponential atmospheric density bands (h0_km, rho0_kg_m3, H_km)
_ATMO_BANDS = [
    (150.0, 2.07e-9, 22.5),
    (200.0, 2.789e-10, 37.1),
    (250.0, 7.248e-11, 45.5),
    (300.0, 2.418e-11, 53.6),
    (350.0, 9.518e-12, 53.3),
    (400.0, 3.725e-12, 58.2),
]


def _vleo_density_kg_m3(alt_km: float) -> float:
    """Estimate mean atmospheric density (kg/m^3) for 120-550 km VLEO."""
    if alt_km < 120.0 or alt_km > 550.0:
        raise ValueError("alt_km must be within [120, 550] km for VLEO model")
    chosen = _ATMO_BANDS[0]
    for band in _ATMO_BANDS:
        if alt_km >= band[0]:
            chosen = band
    h0, rho0, scale_h = chosen
    return rho0 * math.exp(-(alt_km - h0) / scale_h)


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


def vleo_drag_propulsion_budget(
    alt_km: float,
    area_m2: float,
    cd: float = 2.2,
    thrust_mn: float = 0.0,
    intake_area_m2: float = 0.0,
) -> dict[str, float | bool]:
    """Compute VLEO orbital speed, atmospheric density, drag (mN), intake mass flow, and thrust margin."""
    if area_m2 <= 0 or cd <= 0 or thrust_mn < 0 or intake_area_m2 < 0:
        raise ValueError("area_m2 and cd must be positive; thrust_mn and intake_area_m2 must be >= 0")
    rho = _vleo_density_kg_m3(alt_km)
    r_km = EARTH_RADIUS_KM + alt_km
    v_m_s = math.sqrt(EARTH_MU_KM3_S2 / r_km) * 1000.0
    drag_n = 0.5 * rho * (v_m_s ** 2) * cd * area_m2
    drag_mn = drag_n * 1000.0
    mass_flow_mg_s = rho * v_m_s * intake_area_m2 * 1e6
    margin_mn = thrust_mn - drag_mn
    return {
        "alt_km": alt_km,
        "orbital_velocity_m_s": round(v_m_s, 2),
        "density_kg_m3": float(f"{rho:.4e}"),
        "drag_mn": round(drag_mn, 4),
        "thrust_mn": round(thrust_mn, 4),
        "thrust_margin_mn": round(margin_mn, 4),
        "drag_compensated": margin_mn >= 0.0 if thrust_mn > 0 else False,
        "intake_mass_flow_mg_s": round(mass_flow_mg_s, 4),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Orbital mechanics & VLEO calculator.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_h = sub.add_parser("hohmann")
    p_h.add_argument("--r1-km", type=float, required=True)
    p_h.add_argument("--r2-km", type=float, required=True)
    p_h.add_argument("--mu", type=float, default=EARTH_MU_KM3_S2)

    p_v = sub.add_parser("vleo-budget")
    p_v.add_argument("--alt-km", type=float, required=True)
    p_v.add_argument("--area-m2", type=float, required=True)
    p_v.add_argument("--cd", type=float, default=2.2)
    p_v.add_argument("--thrust-mn", type=float, default=0.0)
    p_v.add_argument("--intake-area-m2", type=float, default=0.0)

    args = parser.parse_args(argv)
    if args.cmd == "hohmann":
        res = hohmann_transfer(args.r1_km, args.r2_km, args.mu)
    else:
        res = vleo_drag_propulsion_budget(
            args.alt_km,
            args.area_m2,
            args.cd,
            args.thrust_mn,
            args.intake_area_m2,
        )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
