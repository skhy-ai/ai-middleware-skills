#!/usr/bin/env python3
"""Stdlib-only Lipinski Rule-of-5 and Veber oral bioavailability checker."""

from __future__ import annotations

import argparse
import json
from typing import Any


def check_descriptors(mw: float, clogp: float, hbd: int, hba: int, tpsa: float = 0.0, rotbonds: int = 0) -> dict[str, Any]:
    """Evaluate Lipinski Ro5 and Veber rules from molecular descriptors."""
    ro5_violations: list[str] = []
    if mw > 500:
        ro5_violations.append("mw>500")
    if clogp > 5:
        ro5_violations.append("clogp>5")
    if hbd > 5:
        ro5_violations.append("hbd>5")
    if hba > 10:
        ro5_violations.append("hba>10")

    veber_violations: list[str] = []
    if tpsa > 140:
        veber_violations.append("tpsa>140")
    if rotbonds > 10:
        veber_violations.append("rotbonds>10")

    return {
        "ro5_pass": len(ro5_violations) <= 1,
        "ro5_violations": ro5_violations,
        "veber_pass": len(veber_violations) == 0,
        "veber_violations": veber_violations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check Lipinski Ro5 and Veber descriptors.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_chk = sub.add_parser("check")
    p_chk.add_argument("--mw", type=float, required=True)
    p_chk.add_argument("--clogp", type=float, required=True)
    p_chk.add_argument("--hbd", type=int, required=True)
    p_chk.add_argument("--hba", type=int, required=True)
    p_chk.add_argument("--tpsa", type=float, default=0.0)
    p_chk.add_argument("--rotbonds", type=int, default=0)
    args = parser.parse_args(argv)
    print(json.dumps(check_descriptors(args.mw, args.clogp, args.hbd, args.hba, args.tpsa, args.rotbonds), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
