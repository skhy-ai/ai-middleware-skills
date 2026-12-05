#!/usr/bin/env python3
"""Stdlib-only i18n locale key parity and local image integrity auditor."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", ".build", "__pycache__"}
SRC_EXTS = {".ts", ".tsx", ".js", ".jsx", ".html", ".md", ".json"}
IMG_REF_RE = re.compile(r"""(?:src|href|image)\s*[:=]\s*["'](/images/[^"']+|/assets/[^"']+)["']""")


def _flatten_keys(obj: Any, prefix: str = "") -> set[str]:
    keys: set[str] = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            full = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, dict):
                keys |= _flatten_keys(v, full)
            else:
                keys.add(full)
    return keys


def audit_locales(locales_dir: Path, base_locale: str = "en") -> dict[str, Any]:
    """Compare flattened JSON keys across all locale files against the base locale."""
    if not locales_dir.is_dir():
        return {"present": False, "missing_keys": {}, "extra_keys": {}}

    locale_maps: dict[str, set[str]] = {}
    for p in sorted(locales_dir.glob("*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        locale_maps[p.stem] = _flatten_keys(data)
    for sub in sorted(locales_dir.iterdir()):
        if sub.is_dir():
            merged: set[str] = set()
            for p in sub.glob("*.json"):
                merged |= _flatten_keys(json.loads(p.read_text(encoding="utf-8")), prefix=p.stem)
            if merged:
                locale_maps[sub.name] = merged

    if not locale_maps:
        return {"present": False, "missing_keys": {}, "extra_keys": {}}

    base_name = base_locale if base_locale in locale_maps else next(iter(locale_maps))
    base_keys = locale_maps[base_name]
    missing: dict[str, list[str]] = {}
    extra: dict[str, list[str]] = {}

    for loc, keys in locale_maps.items():
        if loc == base_name:
            continue
        m = sorted(base_keys - keys)
        e = sorted(keys - base_keys)
        if m:
            missing[loc] = m
        if e:
            extra[loc] = e

    return {"present": True, "base_locale": base_name, "missing_keys": missing, "extra_keys": extra}


def audit_local_images(repo: Path) -> list[str]:
    """Find /images/... or /assets/... references that do not exist under public/ or repo root."""
    broken: set[str] = set()
    for path in repo.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in SRC_EXTS or path.stat().st_size > 1_048_576:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for ref in IMG_REF_RE.findall(text):
            rel = ref.lstrip("/")
            if not (repo / "public" / rel).exists() and not (repo / rel).exists():
                broken.add(ref)
    return sorted(broken)


def audit_repo(repo: Path, locales_dir: Path, base_locale: str = "en") -> dict[str, Any]:
    loc_report = audit_locales(locales_dir, base_locale=base_locale)
    broken_imgs = audit_local_images(repo)
    issues = sum(len(v) for v in loc_report["missing_keys"].values()) + len(broken_imgs)
    return {
        "repo": str(repo.resolve()),
        "issues_found": issues,
        "locales": loc_report,
        "broken_local_images": broken_imgs,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit i18n locale parity and local image links.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_audit = sub.add_parser("audit")
    p_audit.add_argument("--repo", default=".")
    p_audit.add_argument("--locales-dir", default="src/locales")
    p_audit.add_argument("--base-locale", default="en")
    p_audit.add_argument("--output", default="")
    args = parser.parse_args(argv)

    repo = Path(args.repo)
    loc_dir = Path(args.locales_dir)
    if not loc_dir.is_absolute():
        loc_dir = repo / loc_dir

    report = audit_repo(repo, loc_dir, base_locale=args.base_locale)
    payload = json.dumps(report, indent=2)
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload, encoding="utf-8")
    print(payload)
    return 1 if report["issues_found"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
