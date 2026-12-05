#!/usr/bin/env python3
"""Stdlib-only product catalog and configurator preset parity checker."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def check_catalog(products: list[dict[str, Any]], presets: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Validate product SKUs, pricing, media, and preset-to-SKU references."""
    errors: list[str] = []
    seen_skus: set[str] = set()

    for idx, p in enumerate(products):
        sku = str(p.get("sku", "")).strip()
        if not sku:
            errors.append(f"product[{idx}]: missing sku")
        elif sku in seen_skus:
            errors.append(f"product[{idx}]: duplicate sku '{sku}'")
        else:
            seen_skus.add(sku)
        if not p.get("name"):
            errors.append(f"{sku or idx}: missing name")
        price = p.get("price")
        if not isinstance(price, (int, float)) or price < 0:
            errors.append(f"{sku or idx}: invalid price {price}")
        if not p.get("image"):
            errors.append(f"{sku or idx}: missing image")

    for idx, pre in enumerate(presets or []):
        pid = pre.get("id", idx)
        sku = pre.get("sku")
        if sku and sku not in seen_skus:
            errors.append(f"preset[{pid}]: unknown sku '{sku}'")

    return {"valid": len(errors) == 0, "products": len(products), "presets": len(presets or []), "errors": errors}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check catalog and preset SKU parity.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_chk = sub.add_parser("check")
    p_chk.add_argument("--catalog", required=True)
    p_chk.add_argument("--presets", default="")
    args = parser.parse_args(argv)

    products = json.loads(Path(args.catalog).read_text(encoding="utf-8"))
    presets = json.loads(Path(args.presets).read_text(encoding="utf-8")) if args.presets else []
    res = check_catalog(products, presets)
    print(json.dumps(res, indent=2))
    return 0 if res["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
