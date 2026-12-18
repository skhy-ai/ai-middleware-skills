#!/usr/bin/env python3
"""Static HTML hygiene and filter-wiring validator for geospatial & 3D viewers.

Stdlib-only CLI invoked via `uv run --no-project scripts/validate_viewer.py`.
All subcommands write structured JSON via --output and exit 1 on failed checks.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


REMOTE_ASSET_RE = re.compile(
    r"""<(?:script|link)\b[^>]*(?:src|href)\s*=\s*["'](https?://[^"']+)["']""",
    re.IGNORECASE,
)
FAVICON_DATA_RE = re.compile(
    r"""<link\b[^>]*rel\s*=\s*["'](?:shortcut\s+)?icon["'][^>]*href\s*=\s*["']data:""",
    re.IGNORECASE,
)
VIEWPORT_FULL_HEIGHT_RE = re.compile(r"(?:max-height|height)\s*:\s*100vh\b", re.IGNORECASE)
SAFE_HUD_CLEARANCE_RE = re.compile(r"calc\(\s*100vh\s*-\s*(?:3[0-9]|[4-9][0-9]|\d{3,})px\s*\)", re.IGNORECASE)
DISPOSE_RE = re.compile(r"\.dispose\(\s*\)|\.remove\(\s*\)", re.IGNORECASE)


def audit_html(html_path: Path, offline: bool) -> dict[str, Any]:
  """Audits a viewer HTML file for offline safety, favicon hygiene, HUD clearance, and cleanup."""
  if not html_path.is_file():
    raise FileNotFoundError(f"HTML file not found: {html_path}")

  text = html_path.read_text(encoding="utf-8-sig")
  issues: list[dict[str, str]] = []
  warnings: list[dict[str, str]] = []

  has_data_favicon = bool(FAVICON_DATA_RE.search(text))
  if not has_data_favicon:
    issues.append({
        "check": "favicon_data_uri",
        "message": 'Missing `<link rel="icon" href="data:,">`, which causes /favicon.ico 404 errors in standalone viewers.',
    })

  remote_refs = REMOTE_ASSET_RE.findall(text)
  if offline and remote_refs:
    issues.append({
        "check": "offline_vendoring",
        "message": f"Found external CDN URL(s) in --offline mode: {', '.join(remote_refs[:5])}",
    })
  elif remote_refs:
    warnings.append({
        "check": "remote_assets",
        "message": f"Uses remote script/link URLs (not air-gap safe): {', '.join(remote_refs[:5])}",
    })

  uses_raw_100vh = bool(VIEWPORT_FULL_HEIGHT_RE.search(text))
  has_hud_clearance = bool(SAFE_HUD_CLEARANCE_RE.search(text))
  if uses_raw_100vh and not has_hud_clearance:
    issues.append({
        "check": "hud_bottom_clearance",
        "message": "Found raw `100vh` without `calc(100vh - >=30px)` HUD clearance against bottom status/legend bars.",
    })

  has_cleanup = bool(DISPOSE_RE.search(text))
  if not has_cleanup:
    warnings.append({
        "check": "resource_cleanup",
        "message": "No `.dispose()` or `.remove()` cleanup call detected; verify WebGL/map teardown on view unload.",
    })

  return {
      "htmlPath": str(html_path),
      "offlineMode": offline,
      "passed": len(issues) == 0,
      "checks": {
          "faviconDataUri": has_data_favicon,
          "remoteAssetCount": len(remote_refs),
          "hudBottomClearance": has_hud_clearance or not uses_raw_100vh,
          "cleanupHookDetected": has_cleanup,
      },
      "issues": issues,
      "warnings": warnings,
  }


def check_filters(html_path: Path, fields: list[str]) -> dict[str, Any]:
  """Checks that every declared filter field appears bound as an HTML control id/attribute and listener."""
  if not html_path.is_file():
    raise FileNotFoundError(f"HTML file not found: {html_path}")
  if not fields:
    raise ValueError("--fields must specify at least one non-empty filter key.")

  text = html_path.read_text(encoding="utf-8-sig")
  missing: list[str] = []
  matched: dict[str, bool] = {}

  for field in fields:
    escaped = re.escape(field)
    id_or_attr = re.search(
        rf"""(?:id|name|data-filter)\s*=\s*["'][^"']*{escaped}[^"']*["']""",
        text,
        re.IGNORECASE,
    )
    js_ref = re.search(rf"""['"][^'"]*{escaped}[^'"]*['"]""", text, re.IGNORECASE)
    ok = bool(id_or_attr and js_ref)
    matched[field] = ok
    if not ok:
      missing.append(field)

  return {
      "htmlPath": str(html_path),
      "fields": fields,
      "passed": len(missing) == 0,
      "matched": matched,
      "missing": missing,
  }


def _write_json(path: Path, payload: dict[str, Any]) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> int:
  parser = argparse.ArgumentParser(description="Validate geospatial/3D HTML viewer hygiene and filter bindings.")
  sub = parser.add_subparsers(dest="command", required=True)

  p_audit = sub.add_parser("audit-html", help="Audit HTML viewer for offline assets, favicon, and HUD clearance.")
  p_audit.add_argument("--html", required=True, help="Path to viewer HTML file")
  p_audit.add_argument("--offline", action="store_true", help="Fail if external http/https script or CSS CDNs exist")
  p_audit.add_argument("--output", required=True, help="Output JSON report path")

  p_filters = sub.add_parser("check-filters", help="Verify entity filter controls exist for all required keys.")
  p_filters.add_argument("--html", required=True, help="Path to viewer HTML file")
  p_filters.add_argument("--fields", required=True, help="Comma-separated required filter field names")
  p_filters.add_argument("--output", required=True, help="Output JSON report path")

  args = parser.parse_args()
  try:
    if args.command == "audit-html":
      result = audit_html(Path(args.html), offline=args.offline)
    else:
      fields = [f.strip() for f in args.fields.split(",") if f.strip()]
      result = check_filters(Path(args.html), fields=fields)
  except Exception as exc:
    print(f"Error: {exc}", file=sys.stderr)
    return 1

  out_path = Path(args.output)
  _write_json(out_path, result)
  if not result["passed"]:
    print(f"Validation failed. Report written to: {out_path}", file=sys.stderr)
    return 1
  print(f"Success! Validation passed. Report written to: {out_path}")
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
