#!/usr/bin/env python3
"""Stdlib-only Supabase SQL migration auditor."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

CREATE_TABLE_RE = re.compile(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([a-zA-Z0-9_.\"]+)", re.I)
ENABLE_RLS_RE = re.compile(r"ENABLE\s+ROW\s+LEVEL\s+SECURITY", re.I)
DESTRUCTIVE_RE = re.compile(r"\bDROP\s+(?:TABLE|COLUMN)\b", re.I)
SERVICE_KEY_RE = re.compile(r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}")


def audit_migrations(migrations_dir: Path) -> dict[str, Any]:
    """Audit .sql migration files for missing RLS, destructive drops, and hardcoded JWTs."""
    findings: list[dict[str, str]] = []
    sql_files = sorted(migrations_dir.glob("*.sql")) if migrations_dir.is_dir() else []

    for sql_path in sql_files:
        text = sql_path.read_text(encoding="utf-8", errors="ignore")
        name = sql_path.name
        if CREATE_TABLE_RE.search(text) and not ENABLE_RLS_RE.search(text):
            findings.append({"severity": "warning", "file": name, "message": "CREATE TABLE without ENABLE ROW LEVEL SECURITY"})
        if DESTRUCTIVE_RE.search(text):
            findings.append({"severity": "warning", "file": name, "message": "Destructive DROP TABLE/COLUMN detected; verify expand/contract safety"})
        if SERVICE_KEY_RE.search(text):
            findings.append({"severity": "error", "file": name, "message": "Possible hardcoded JWT/service key in SQL"})

    errors = sum(1 for f in findings if f["severity"] == "error")
    return {"valid": errors == 0, "files_scanned": len(sql_files), "findings": findings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Supabase SQL migrations.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_aud = sub.add_parser("audit")
    p_aud.add_argument("--migrations-dir", default="supabase/migrations")
    args = parser.parse_args(argv)

    res = audit_migrations(Path(args.migrations_dir))
    print(json.dumps(res, indent=2))
    return 0 if res["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
