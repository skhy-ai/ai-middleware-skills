#!/usr/bin/env python3
"""Stdlib-only LLM evaluation & probe suite scaffolder."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

VALID_MODES = ("text", "vision", "multi-turn", "judge")


def build_suite_manifest(name: str, modes: list[str]) -> dict[str, Any]:
    """Build a structured probe suite manifest for the requested evaluation modes."""
    selected = [m.strip() for m in modes if m.strip() in VALID_MODES]
    if not selected:
        raise ValueError(f"No valid modes selected. Choose from: {', '.join(VALID_MODES)}")

    probes: list[dict[str, Any]] = []
    if "text" in selected:
        probes.append({
            "id": "text-json-contract",
            "mode": "text",
            "prompt": "Return a JSON object with keys 'status' and 'summary'.",
            "assertions": [{"type": "json_keys", "keys": ["status", "summary"]}],
        })
    if "vision" in selected:
        probes.append({
            "id": "vision-ui-state",
            "mode": "vision",
            "image_path": "fixtures/sample.png",
            "prompt": "Identify the primary error banner text in this screenshot.",
            "assertions": [{"type": "contains_any", "values": ["error", "failed"]}],
        })
    if "multi-turn" in selected:
        probes.append({
            "id": "multi-turn-constraint-retention",
            "mode": "multi-turn",
            "turns": [
                {"role": "user", "content": "Always answer in JSON."},
                {"role": "user", "content": "List two HTTP status codes for timeouts."},
            ],
            "assertions": [{"type": "is_valid_json"}],
        })
    if "judge" in selected:
        probes.append({
            "id": "judge-groundedness",
            "mode": "judge",
            "prompt": "Summarize the attached architecture decision without inventing metrics.",
            "rubric_ref": "judge_rubric.json",
            "pass_score": 4,
        })

    return {
        "suite": name,
        "version": "1.0",
        "modes": selected,
        "budgets": {"max_latency_ms": 15000, "min_pass_rate": 0.9},
        "probes": probes,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scaffold LLM & agent probe suites.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_scaf = sub.add_parser("scaffold")
    p_scaf.add_argument("--name", required=True)
    p_scaf.add_argument("--modes", default="text,multi-turn,judge")
    p_scaf.add_argument("--output", default="evals")
    args = parser.parse_args(argv)

    manifest = build_suite_manifest(args.name, args.modes.split(","))
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    suite_path = out_dir / f"{args.name}.suite.json"
    suite_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Wrote {suite_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
