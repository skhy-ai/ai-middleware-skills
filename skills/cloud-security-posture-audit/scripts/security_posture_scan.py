#!/usr/bin/env python3
"""Stdlib-only security posture scanner for CSP, CORS, IAM wildcards, and secrets."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", ".build", "__pycache__"}
SCAN_EXTS = {".html", ".htm", ".json", ".toml", ".yaml", ".yml", ".ts", ".tsx", ".js", ".py", ".tf", ".conf"}

RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    ("csp-unsafe-eval", "warning", re.compile(r"Content-Security-Policy[^;\n]*'unsafe-eval'", re.I), "CSP allows 'unsafe-eval'"),
    ("csp-unsafe-inline-script", "warning", re.compile(r"script-src[^;\n]*'unsafe-inline'", re.I), "CSP script-src allows 'unsafe-inline'"),
    ("cors-wildcard", "warning", re.compile(r"Access-Control-Allow-Origin[\"':\s=]+\*", re.I), "Wildcard CORS origin '*' detected"),
    ("iam-wildcard", "error", re.compile(r'"Action"\s*:\s*"\*"', re.I), "Wildcard IAM Action '*' detected"),
    ("hardcoded-aws-key", "error", re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "Possible hardcoded AWS access key"),
    ("private-key", "error", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), "Private key material in source"),
]


def scan_repo(repo: Path) -> dict[str, Any]:
    """Scan repository files for common CSP, CORS, IAM, and secret posture issues."""
    findings: list[dict[str, str]] = []
    for path in repo.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in SCAN_EXTS:
            continue
        if path.stat().st_size > 1_048_576:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        rel = str(path.relative_to(repo)).replace("\\", "/")
        for rule_id, severity, pattern, msg in RULES:
            if pattern.search(text):
                findings.append({"rule": rule_id, "severity": severity, "path": rel, "message": msg})

    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {
        "repo": str(repo.resolve()),
        "summary": {"errors": errors, "warnings": warnings, "total": len(findings)},
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan repository for CSP, CORS, IAM, and secret issues.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_scan = sub.add_parser("scan")
    p_scan.add_argument("--repo", default=".")
    p_scan.add_argument("--output", default="")
    args = parser.parse_args(argv)

    report = scan_repo(Path(args.repo))
    payload = json.dumps(report, indent=2)
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload, encoding="utf-8")
    print(payload)
    return 1 if report["summary"]["errors"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
