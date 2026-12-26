#!/usr/bin/env python3
"""Thin open-source client shim for compiled Vidur engine 'arch-graph-planner'.

Delegates execution to local Vidur (via skills/_shared/vidur_client.py) so zero
proprietary engine code ships in ai-middleware-skills.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

for _parent in Path(__file__).resolve().parents:
    for _cand in (_parent / "_shared", _parent / "skills" / "_shared"):
        if (_cand / "vidur_client.py").is_file() and str(_cand) not in sys.path:
            sys.path.insert(0, str(_cand))
            break

from vidur_client import run_via_vidur  # noqa: E402

SLUG = 'arch-graph-planner'
KNOWN_ACTIONS = ('build', 'sync', 'summary', 'read-segment', 'sequence', 'flows', 'class-diagram', 'query', 'search', 'traverse', 'impact', 'diff', 'orphans', 'export-html')


def _parse_kv_args(tokens: List[str]) -> tuple[str, Dict[str, Any], Optional[str]]:
    """Parse `<action> [--flag value | --bool-flag]` into (action, args, repo)."""
    action = 'summary'
    idx = 0
    if tokens and not tokens[0].startswith("-"):
        action = tokens[0]
        idx = 1

    args: Dict[str, Any] = {}
    repo: Optional[str] = None
    while idx < len(tokens):
        tok = tokens[idx]
        if tok.startswith("--"):
            key = tok[2:].replace("-", "_")
            if idx + 1 < len(tokens) and not tokens[idx + 1].startswith("--"):
                val: Any = tokens[idx + 1]
                idx += 2
            else:
                val = True
                idx += 1
            if key == "repo" and "repo" not in args:
                repo = str(val)
                args[key] = str(val)
            elif key in args:
                prev = args[key]
                args[key] = [*prev, val] if isinstance(prev, list) else [prev, val]
            else:
                args[key] = val
        else:
            args.setdefault("positional", []).append(tok)
            idx += 1
    return action, args, repo


def main(argv: Optional[List[str]] = None) -> int:
    tokens = list(sys.argv[1:] if argv is None else argv)
    if "--help" in tokens or "-h" in tokens:
        print("Thin client for compiled Vidur engine: " + SLUG)
        print("Actions: " + ", ".join(KNOWN_ACTIONS))
        return 0

    action, args, repo = _parse_kv_args(tokens)
    res = run_via_vidur(SLUG, action, args=args, repo=repo)
    report = res.get("result", res)
    out_text = json.dumps(report, indent=2)

    out_path = args.get("output") if False else None
    if out_path:
        p = Path(str(out_path))
        p.parent.mkdir(parents=True, exist_ok=True)
        payload = report.get("report", report) if isinstance(report, dict) else report
        p.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    else:
        print(out_text)

    if isinstance(report, dict) and "exit_code" in report:
        return int(report["exit_code"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
