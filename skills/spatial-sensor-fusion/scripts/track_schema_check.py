#!/usr/bin/env python3
"""Stdlib-only multi-sensor track JSON validator."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def validate_tracks(tracks: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate a list of fused sensor track dictionaries."""
    errors: list[str] = []
    for idx, t in enumerate(tracks):
        for req in ("track_id", "timestamp", "confidence", "sensor_sources"):
            if req not in t:
                errors.append(f"track[{idx}]: missing '{req}'")
        conf = t.get("confidence")
        if isinstance(conf, (int, float)) and not (0.0 <= float(conf) <= 1.0):
            errors.append(f"track[{idx}]: confidence {conf} out of [0, 1]")
        lat = t.get("lat")
        lon = t.get("lon")
        if lat is not None and not (-90.0 <= float(lat) <= 90.0):
            errors.append(f"track[{idx}]: invalid lat {lat}")
        if lon is not None and not (-180.0 <= float(lon) <= 180.0):
            errors.append(f"track[{idx}]: invalid lon {lon}")
        sources = t.get("sensor_sources")
        if sources is not None and (not isinstance(sources, list) or len(sources) == 0):
            errors.append(f"track[{idx}]: sensor_sources must be a non-empty list")
    return {"valid": len(errors) == 0, "count": len(tracks), "errors": errors}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate multi-sensor fused track JSON.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_val = sub.add_parser("validate")
    p_val.add_argument("--file", required=True)
    args = parser.parse_args(argv)
    data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    tracks = data if isinstance(data, list) else data.get("tracks", [])
    res = validate_tracks(tracks)
    print(json.dumps(res, indent=2))
    return 0 if res["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
