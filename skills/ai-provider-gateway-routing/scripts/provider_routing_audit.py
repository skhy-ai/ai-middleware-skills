#!/usr/bin/env python3
"""Stdlib-only provider routing configuration auditor."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def audit_routing_config(config: dict[str, Any]) -> dict[str, Any]:
    """Validate provider/model routing entries for fallbacks, timeouts, and deprecations."""
    models = config.get("models", [])
    known_ids = {m.get("id") for m in models if m.get("id")}
    errors: list[str] = []
    warnings: list[str] = []

    for m in models:
        mid = m.get("id", "<missing-id>")
        if not m.get("provider"):
            errors.append(f"{mid}: missing 'provider'")
        timeout_s = m.get("timeout_s", 30)
        if not (1 <= float(timeout_s) <= 120):
            warnings.append(f"{mid}: timeout_s={timeout_s} outside recommended [1, 120]")
        fb = m.get("fallback_id")
        if fb:
            if fb == mid:
                errors.append(f"{mid}: self-referential fallback_id")
            elif fb not in known_ids:
                errors.append(f"{mid}: fallback_id '{fb}' not found in models")
        if m.get("deprecated") and not m.get("replacement_id"):
            errors.append(f"{mid}: deprecated=true without replacement_id")

    return {"valid": len(errors) == 0, "errors": errors, "warnings": warnings, "model_count": len(models)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit AI provider routing config.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_aud = sub.add_parser("audit")
    p_aud.add_argument("--config", required=True)
    args = parser.parse_args(argv)
    data = json.loads(Path(args.config).read_text(encoding="utf-8"))
    res = audit_routing_config(data)
    print(json.dumps(res, indent=2))
    return 0 if res["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
