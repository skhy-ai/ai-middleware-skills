#!/usr/bin/env python3
"""Parametric 3D CAD workbench scaffolder, STL mesh inspector, and URL parameter codec.

Stdlib-only CLI invoked via `uv run --no-project scripts/cad_workbench.py`.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import struct
import sys
from pathlib import Path
from typing import Any


TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "templates" / "workbench_shell.html.tmpl"
MAX_URL_TOKEN_CHARS = 2048


def _write_json(path: Path, payload: dict[str, Any]) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
  return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
  return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _validate_schema(schema: Any) -> list[dict[str, Any]]:
  if not isinstance(schema, list) or not schema:
    raise ValueError("Schema JSON must be a non-empty list of parameter objects.")
  validated: list[dict[str, Any]] = []
  seen_keys: set[str] = set()
  for idx, entry in enumerate(schema):
    if not isinstance(entry, dict):
      raise ValueError(f"Schema item {idx} must be an object.")
    key = str(entry.get("key", "")).strip()
    if not key or key in seen_keys:
      raise ValueError(f"Schema item {idx} has missing or duplicate 'key'.")
    seen_keys.add(key)
    for req in ("min", "max", "default"):
      val = entry.get(req)
      if not isinstance(val, (int, float)) or not math.isfinite(float(val)):
        raise ValueError(f"Schema key '{key}' field '{req}' must be a finite number.")
    lo, hi, dflt = float(entry["min"]), float(entry["max"]), float(entry["default"])
    if lo >= hi or dflt < lo or dflt > hi:
      raise ValueError(f"Schema key '{key}' violates min <= default <= max ({lo} <= {dflt} <= {hi}).")
    validated.append({
        "key": key,
        "label": str(entry.get("label", key)),
        "min": lo,
        "max": hi,
        "step": float(entry.get("step", round((hi - lo) / 100.0, 6) or 0.01)),
        "default": dflt,
    })
  return validated


def cmd_scaffold(out_dir: Path, title: str, schema_path: Path) -> dict[str, Any]:
  """Generates an offline Three.js CAD workbench HTML shell from a parameter schema."""
  if not TEMPLATE_PATH.is_file():
    raise FileNotFoundError(f"Missing workbench template: {TEMPLATE_PATH}")
  raw_schema = json.loads(schema_path.read_text(encoding="utf-8-sig"))
  schema = _validate_schema(raw_schema)

  resolved_dir = out_dir.resolve()
  resolved_dir.mkdir(parents=True, exist_ok=True)
  html_out = resolved_dir / "index.html"
  tmpl = TEMPLATE_PATH.read_text(encoding="utf-8")
  rendered = tmpl.replace("{{TITLE}}", title.replace("<", "&lt;").replace(">", "&gt;")).replace(
      "{{SCHEMA_JSON}}", json.dumps(schema)
  )
  html_out.write_text(rendered, encoding="utf-8")
  return {
      "passed": True,
      "title": title,
      "htmlPath": str(html_out),
      "parameterCount": len(schema),
      "reminder": "Copy three.min.js into vendor/three.min.js under out-dir for offline execution.",
  }


def _parse_stl_triangles(raw: bytes) -> tuple[str, list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]]]:
  if len(raw) >= 84:
    tri_count = struct.unpack_from("<I", raw, 80)[0]
    expected_len = 84 + tri_count * 50
    is_ascii_header = raw[:5].lower() == b"solid" and b"facet normal" in raw[:512].lower()
    if len(raw) == expected_len and not is_ascii_header:
      tris = []
      offset = 84
      for _ in range(tri_count):
        vals = struct.unpack_from("<12fH", raw, offset)
        offset += 50
        v0 = (vals[3], vals[4], vals[5])
        v1 = (vals[6], vals[7], vals[8])
        v2 = (vals[9], vals[10], vals[11])
        tris.append((v0, v1, v2))
      return "binary", tris

  text = raw.decode("utf-8-sig", errors="strict")
  verts: list[tuple[float, float, float]] = []
  for line in text.splitlines():
    stripped = line.strip()
    if stripped.lower().startswith("vertex "):
      parts = stripped.split()
      if len(parts) != 4:
        raise ValueError(f"Malformed ASCII STL vertex line: {stripped}")
      verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
  if not verts or len(verts) % 3 != 0:
    raise ValueError("Corrupt or empty STL: vertex count is zero or not divisible by 3.")
  tris = [(verts[i], verts[i + 1], verts[i + 2]) for i in range(0, len(verts), 3)]
  return "ascii", tris


def cmd_inspect_stl(stl_path: Path) -> dict[str, Any]:
  """Inspects an ASCII or Binary STL file for bounds, surface area, volume, and validity."""
  if not stl_path.is_file():
    raise FileNotFoundError(f"STL file not found: {stl_path}")
  raw = stl_path.read_bytes()
  fmt, tris = _parse_stl_triangles(raw)
  if not tris:
    raise ValueError(f"STL contains zero triangles: {stl_path}")

  xs, ys, zs = [], [], []
  surface_area = 0.0
  signed_volume6 = 0.0
  degenerate = 0

  for v0, v1, v2 in tris:
    for coord in (*v0, *v1, *v2):
      if not math.isfinite(coord):
        raise ValueError("STL contains non-finite (NaN/Inf) vertex coordinate.")
    xs.extend((v0[0], v1[0], v2[0]))
    ys.extend((v0[1], v1[1], v2[1]))
    zs.extend((v0[2], v1[2], v2[2]))
    c = _cross(_sub(v1, v0), _sub(v2, v0))
    area2 = math.sqrt(c[0] ** 2 + c[1] ** 2 + c[2] ** 2)
    if area2 <= 1e-18:
      degenerate += 1
    surface_area += 0.5 * area2
    signed_volume6 += _dot(v0, _cross(v1, v2))

  bmin = [min(xs), min(ys), min(zs)]
  bmax = [max(xs), max(ys), max(zs)]
  size = [bmax[0] - bmin[0], bmax[1] - bmin[1], bmax[2] - bmin[2]]

  return {
      "passed": True,
      "stlPath": str(stl_path),
      "format": fmt,
      "triangleCount": len(tris),
      "degenerateTriangles": degenerate,
      "boundsMin": [round(v, 6) for v in bmin],
      "boundsMax": [round(v, 6) for v in bmax],
      "dimensions": [round(v, 6) for v in size],
      "surfaceArea": round(surface_area, 6),
      "signedVolume": round(signed_volume6 / 6.0, 6),
  }


def cmd_encode_params(params_path: Path) -> dict[str, Any]:
  """Encodes a JSON object into a URL-safe base64 UTF-8 `?params=` token."""
  payload = json.loads(params_path.read_text(encoding="utf-8-sig"))
  if not isinstance(payload, dict):
    raise ValueError("Parameter payload must be a JSON object.")
  compact = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
  token = base64.urlsafe_b64encode(compact).decode("ascii").rstrip("=")
  if len(token) > MAX_URL_TOKEN_CHARS:
    raise ValueError(f"Encoded ?params= token length {len(token)} exceeds safe URL budget ({MAX_URL_TOKEN_CHARS}).")
  return {"passed": True, "token": token, "length": len(token), "query": f"?params={token}"}


def cmd_decode_params(token: str) -> dict[str, Any]:
  """Decodes a URL-safe base64 `?params=` token into JSON."""
  padded = token.strip() + "=" * ((4 - len(token.strip()) % 4) % 4)
  raw = base64.urlsafe_b64decode(padded.encode("ascii"))
  decoded = json.loads(raw.decode("utf-8"))
  if not isinstance(decoded, dict):
    raise ValueError("Decoded token payload is not a JSON object.")
  return {"passed": True, "params": decoded}


def main() -> int:
  parser = argparse.ArgumentParser(description="Parametric 3D CAD workbench CLI helper.")
  sub = parser.add_subparsers(dest="command", required=True)

  p_scaff = sub.add_parser("scaffold", help="Scaffold an offline Three.js parametric CAD HTML workbench.")
  p_scaff.add_argument("--out-dir", required=True, help="Output directory for index.html")
  p_scaff.add_argument("--title", required=True, help="Workbench window title")
  p_scaff.add_argument("--schema", required=True, help="JSON parameter schema file")
  p_scaff.add_argument("--output", required=True, help="Manifest JSON output path")

  p_stl = sub.add_parser("inspect-stl", help="Inspect binary or ASCII STL geometry metrics.")
  p_stl.add_argument("--stl", required=True, help="Path to .stl file")
  p_stl.add_argument("--output", required=True, help="Metrics JSON output path")

  p_enc = sub.add_parser("encode-params", help="Encode JSON parameters as a URL-safe base64 token.")
  p_enc.add_argument("--params", required=True, help="Input JSON parameters file")
  p_enc.add_argument("--output", required=True, help="Encoded token JSON output path")

  p_dec = sub.add_parser("decode-params", help="Decode a URL-safe base64 ?params= token.")
  p_dec.add_argument("--token", required=True, help="Base64 URL token string")
  p_dec.add_argument("--output", required=True, help="Decoded JSON output path")

  args = parser.parse_args()
  try:
    if args.command == "scaffold":
      result = cmd_scaffold(Path(args.out_dir), args.title, Path(args.schema))
    elif args.command == "inspect-stl":
      result = cmd_inspect_stl(Path(args.stl))
    elif args.command == "encode-params":
      result = cmd_encode_params(Path(args.params))
    else:
      result = cmd_decode_params(args.token)
  except Exception as exc:
    print(f"Error: {exc}", file=sys.stderr)
    return 1

  out_path = Path(args.output)
  _write_json(out_path, result)
  print(f"Success! Output written to: {out_path}")
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
