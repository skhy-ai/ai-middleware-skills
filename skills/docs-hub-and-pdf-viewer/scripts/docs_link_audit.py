#!/usr/bin/env python3
"""Stdlib-only Markdown relative link auditor."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", ".build", "__pycache__"}
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def audit_markdown_links(repo: Path) -> dict[str, Any]:
    """Scan Markdown files in repo for broken relative file links."""
    broken: list[dict[str, str]] = []
    files_scanned = 0

    for md_path in repo.rglob("*.md"):
        if any(part in SKIP_DIRS for part in md_path.parts):
            continue
        files_scanned += 1
        text = md_path.read_text(encoding="utf-8", errors="ignore")
        for raw_target in MD_LINK_RE.findall(text):
            target = raw_target.strip().split(" ")[0]
            if not target or target.startswith(("http://", "https://", "mailto:", "#", "file://")):
                continue
            rel_file = target.split("#", 1)[0]
            if not rel_file:
                continue
            resolved = (md_path.parent / rel_file).resolve()
            if not resolved.exists():
                broken.append({
                    "source": str(md_path.relative_to(repo)).replace("\\", "/"),
                    "target": raw_target,
                })

    return {"valid": len(broken) == 0, "files_scanned": files_scanned, "broken_links": broken}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit relative links in Markdown docs.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_aud = sub.add_parser("audit")
    p_aud.add_argument("--repo", default=".")
    p_aud.add_argument("--output", default="")
    args = parser.parse_args(argv)

    res = audit_markdown_links(Path(args.repo))
    payload = json.dumps(res, indent=2)
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload, encoding="utf-8")
    print(payload)
    return 0 if res["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
