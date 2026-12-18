#!/usr/bin/env python3
"""Audit CLI for static catalogs, constraint-gated rankings, and dual-audience briefs.

Stdlib-only CLI invoked via `uv run --no-project scripts/decision_audit.py`.
Every check fails loudly (exit code 1) while writing a structured JSON report via --output.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


IMG_SRC_RE = re.compile(r"""<img\b[^>]*\bsrc\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")


class _VisibleTextExtractor(HTMLParser):
  """Extracts visible HTML body text outside script/style tags."""

  def __init__(self) -> None:
    super().__init__()
    self._skip_depth = 0
    self.parts: list[str] = []

  def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
    if tag.lower() in ("script", "style"):
      self._skip_depth += 1

  def handle_endtag(self, tag: str) -> None:
    if tag.lower() in ("script", "style") and self._skip_depth > 0:
      self._skip_depth -= 1

  def handle_data(self, data: str) -> None:
    if self._skip_depth == 0:
      self.parts.append(data)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _load_json(path: Path) -> Any:
  if not path.is_file():
    raise FileNotFoundError(f"JSON file not found: {path}")
  return json.loads(path.read_text(encoding="utf-8-sig"))


def cmd_audit_catalog(catalog_path: Path, tiers_path: Path) -> dict[str, Any]:
  """Audits static component catalog entries and exact pricing-tier resolution."""
  catalog_raw = _load_json(catalog_path)
  tiers_raw = _load_json(tiers_path)

  items = catalog_raw.get("items", catalog_raw) if isinstance(catalog_raw, dict) else catalog_raw
  if not isinstance(items, list) or not items:
    raise ValueError("Catalog must contain a non-empty list of component items.")

  tiers: dict[str, Any] = tiers_raw.get("tiers", tiers_raw) if isinstance(tiers_raw, dict) else {}
  if not isinstance(tiers, dict) or not tiers:
    raise ValueError("Pricing tiers file must be a non-empty JSON object keyed by tier ID.")

  issues: list[dict[str, str]] = []
  tier_keys = set(tiers.keys())
  for tier_id, cost in tiers.items():
    if not isinstance(cost, (int, float)) or not math.isfinite(float(cost)) or float(cost) < 0:
      issues.append({"id": tier_id, "check": "tier_cost_valid", "message": f"Invalid ROM cost for tier '{tier_id}': {cost}"})

  forbidden_solver_fields = ("score", "isFeasible", "rank", "systemMargin", "disqualificationReason")
  for idx, item in enumerate(items):
    if not isinstance(item, dict):
      issues.append({"id": str(idx), "check": "item_shape", "message": "Catalog item is not a JSON object."})
      continue
    cid = str(item.get("id") or item.get("name") or f"item_{idx}")
    tier_key = item.get("pricingTier") or item.get("tier")
    if not tier_key or tier_key not in tier_keys:
      issues.append({
          "id": cid,
          "check": "exact_pricing_tier",
          "message": f"Catalog item '{cid}' tier '{tier_key}' missing from pricing tiers (silent fallback forbidden).",
      })
    for num_field in ("massKg", "unitCostUsd"):
      if num_field in item:
        val = item[num_field]
        if not isinstance(val, (int, float)) or not math.isfinite(float(val)) or float(val) < 0:
          issues.append({"id": cid, "check": "finite_non_negative", "message": f"'{cid}.{num_field}' invalid: {val}"})
    for leaked in forbidden_solver_fields:
      if leaked in item:
        issues.append({
            "id": cid,
            "check": "catalog_solver_separation",
            "message": f"Static catalog item '{cid}' contains runtime solver field '{leaked}'.",
        })

  return {
      "passed": len(issues) == 0,
      "catalogCount": len(items),
      "tierCount": len(tiers),
      "issueCount": len(issues),
      "issues": issues,
  }


def cmd_validate_ranking(results_path: Path, gates_path: Path) -> dict[str, Any]:
  """Validates candidate rankings, feasibility ordering, physical ceilings, and margins."""
  results_raw = _load_json(results_path)
  gates = _load_json(gates_path)
  candidates = results_raw.get("candidates", results_raw) if isinstance(results_raw, dict) else results_raw
  if not isinstance(candidates, list) or not candidates:
    raise ValueError("Results JSON must contain a non-empty list of candidates.")
  if not isinstance(gates, dict):
    raise ValueError("Gates JSON must be an object.")

  min_sys_margin = float(gates.get("minSystemMargin", 0.0))
  ceilings: dict[str, float] = gates.get("physicalCeilings", {})
  floors: dict[str, float] = gates.get("physicalFloors", {})

  issues: list[dict[str, str]] = []
  seen_infeasible = False
  feasible_count = 0

  for idx, cand in enumerate(candidates):
    cid = str(cand.get("id") or cand.get("name") or f"cand_{idx}")
    feasible = bool(cand.get("isFeasible"))
    if feasible:
      feasible_count += 1
      if seen_infeasible:
        issues.append({
            "id": cid,
            "check": "feasible_ordering",
            "message": f"Feasible candidate '{cid}' ranks below an infeasible candidate.",
        })
      if "systemMargin" in cand and float(cand["systemMargin"]) < min_sys_margin:
        issues.append({
            "id": cid,
            "check": "system_margin_gate",
            "message": f"Candidate '{cid}' marked feasible despite systemMargin={cand['systemMargin']} < {min_sys_margin}.",
        })
    else:
      seen_infeasible = True
      reason = str(cand.get("disqualificationReason") or "").strip()
      if len(reason) < 8 or reason.lower() in ("failed", "n/a", "tbd", "failed constraints"):
        issues.append({
            "id": cid,
            "check": "disqualification_reason",
            "message": f"Infeasible candidate '{cid}' lacks a specific plain-English disqualificationReason.",
        })

    metrics = cand.get("metrics", cand)
    for key, cap in ceilings.items():
      if key in metrics and metrics[key] is not None and float(metrics[key]) > float(cap):
        if feasible:
          issues.append({
              "id": cid,
              "check": "physical_ceiling",
              "message": f"Feasible candidate '{cid}' exceeds physical ceiling {key}={metrics[key]} > {cap}.",
          })
    for key, flr in floors.items():
      if key in metrics and metrics[key] is not None and float(metrics[key]) < float(flr):
        if feasible:
          issues.append({
              "id": cid,
              "check": "physical_floor",
              "message": f"Feasible candidate '{cid}' falls below physical floor {key}={metrics[key]} < {flr}.",
          })

  banner_present = bool(isinstance(results_raw, dict) and results_raw.get("noFeasibleWinnerBanner"))
  if feasible_count == 0 and not banner_present:
    issues.append({
        "id": "SUMMARY",
        "check": "zero_winner_banner",
        "message": "Zero candidates are feasible, but 'noFeasibleWinnerBanner' warning is missing.",
    })

  return {
      "passed": len(issues) == 0,
      "candidateCount": len(candidates),
      "feasibleCount": feasible_count,
      "issueCount": len(issues),
      "issues": issues,
  }


def cmd_check_brief(
    exec_html: Path,
    vendors_path: Path,
    asset_root: Path,
    required_kpis: list[str],
) -> dict[str, Any]:
  """Verifies executive brief contains zero vendor leakage, resolved images, and required KPI text."""
  if not exec_html.is_file():
    raise FileNotFoundError(f"Executive HTML not found: {exec_html}")
  vendors_raw = _load_json(vendors_path)
  vendors = vendors_raw.get("vendors", vendors_raw) if isinstance(vendors_raw, dict) else vendors_raw
  if not isinstance(vendors, list):
    raise ValueError("Vendors JSON must be a list or {\"vendors\": [...]} object.")

  html_text = exec_html.read_text(encoding="utf-8-sig")
  extractor = _VisibleTextExtractor()
  extractor.feed(html_text)
  visible_text = " ".join(extractor.parts)

  issues: list[dict[str, str]] = []
  for vendor in vendors:
    v_str = str(vendor).strip()
    if not v_str:
      continue
    if re.search(rf"\b{re.escape(v_str)}\b", visible_text, re.IGNORECASE):
      issues.append({
          "check": "vendor_redaction",
          "message": f"Forbidden vendor/supplier name '{v_str}' leaked into executive brief.",
      })

  root_resolved = asset_root.resolve()
  checked_assets = 0
  for src in IMG_SRC_RE.findall(html_text):
    if src.startswith(("data:", "http://", "https://")):
      continue
    checked_assets += 1
    clean_src = src.split("?", 1)[0].split("#", 1)[0]
    candidate = (exec_html.parent / clean_src).resolve()
    if not candidate.is_relative_to(root_resolved) or not candidate.is_file():
      issues.append({
          "check": "asset_resolution",
          "message": f"Image src '{src}' does not resolve to an existing file inside {root_resolved}.",
      })

  lower_visible = visible_text.lower()
  for kpi in required_kpis:
    if kpi.lower() not in lower_visible:
      issues.append({
          "check": "required_kpi",
          "message": f"Required KPI label '{kpi}' is missing from executive brief visible text.",
      })

  for bad_marker in ("0.00 kg", "mass: 0", "cost: $0", "tbd", "undefined", "nan"):
    if bad_marker in lower_visible:
      issues.append({
          "check": "placeholder_metric",
          "message": f"Suspicious zero/placeholder token '{bad_marker}' found in executive brief.",
      })

  return {
      "passed": len(issues) == 0,
      "execHtml": str(exec_html),
      "checkedAssets": checked_assets,
      "issueCount": len(issues),
      "issues": issues,
  }


def main() -> int:
  parser = argparse.ArgumentParser(description="Audit catalogs, constraint-gated rankings, and executive briefs.")
  sub = parser.add_subparsers(dest="command", required=True)

  p_cat = sub.add_parser("audit-catalog", help="Audit catalog entries and exact pricing-tier lookups.")
  p_cat.add_argument("--catalog", required=True, help="Static component catalog JSON path")
  p_cat.add_argument("--pricing-tiers", required=True, help="Pricing tiers JSON path")
  p_cat.add_argument("--output", required=True, help="Audit JSON output path")

  p_rank = sub.add_parser("validate-ranking", help="Validate ranked candidates against gates and ceilings.")
  p_rank.add_argument("--results", required=True, help="Ranked candidates JSON path")
  p_rank.add_argument("--gates", required=True, help="Gates and physical bounds JSON path")
  p_rank.add_argument("--output", required=True, help="Validation JSON output path")

  p_brief = sub.add_parser("check-brief", help="Audit executive brief for vendor leaks, broken images, and placeholders.")
  p_brief.add_argument("--exec-html", required=True, help="Executive brief HTML path")
  p_brief.add_argument("--vendors", required=True, help="JSON list of forbidden vendor names")
  p_brief.add_argument("--asset-root", required=True, help="Allowed root folder for image assets")
  p_brief.add_argument("--required-kpis", default="", help="Comma-separated required visible KPI labels")
  p_brief.add_argument("--output", required=True, help="Brief audit JSON output path")

  args = parser.parse_args()
  try:
    if args.command == "audit-catalog":
      result = cmd_audit_catalog(Path(args.catalog), Path(args.pricing_tiers))
    elif args.command == "validate-ranking":
      result = cmd_validate_ranking(Path(args.results), Path(args.gates))
    else:
      kpis = [k.strip() for k in args.required_kpis.split(",") if k.strip()]
      result = cmd_check_brief(Path(args.exec_html), Path(args.vendors), Path(args.asset_root), kpis)
  except Exception as exc:
    print(f"Error: {exc}", file=sys.stderr)
    return 1

  out_path = Path(args.output)
  _write_json(out_path, result)
  if not result["passed"]:
    print(f"Audit failed ({result['issueCount']} issue(s)). Report written to: {out_path}", file=sys.stderr)
    return 1
  print(f"Success! Audit passed. Report written to: {out_path}")
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
