#!/usr/bin/env python3
"""Stdlib-only Git repository sanitizer: detects oversized blobs and secret leaks."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import Any

SECRET_FILENAME_PATTERNS = (
    re.compile(r"(^|/)\.env($|\.)", re.I),
    re.compile(r"\.(key|pem|p12|pfx|vault|keystore)$", re.I),
    re.compile(r"(^|/)id_(rsa|ed25519|ecdsa)$", re.I),
)

SECRET_CONTENT_PATTERNS = (
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_pat", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{36,}\b")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
)


def _run_git(repo: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )


def scan_staged_paths(paths: list[str], repo: Path, max_bytes: int) -> dict[str, Any]:
    """Check a list of repo-relative paths for secret filenames, secret content, and size."""
    oversized: list[dict[str, Any]] = []
    secret_files: list[str] = []
    secret_content: list[dict[str, str]] = []

    for rel in paths:
        norm = rel.replace("\\", "/")
        if any(pat.search(norm) for pat in SECRET_FILENAME_PATTERNS):
            secret_files.append(norm)
        full = repo / rel
        if not full.is_file():
            continue
        size = full.stat().st_size
        if size > max_bytes:
            oversized.append({"path": norm, "bytes": size})
        if size <= 1_048_576:
            text = full.read_text(encoding="utf-8", errors="ignore")
            for label, pat in SECRET_CONTENT_PATTERNS:
                if pat.search(text):
                    secret_content.append({"path": norm, "type": label})
    return {
        "oversized_staged": oversized,
        "secret_filenames": secret_files,
        "secret_content": secret_content,
    }


def scan_unpushed_blobs(repo: Path, base: str, max_bytes: int) -> list[dict[str, Any]]:
    """Inspect git objects in base..HEAD for blobs exceeding max_bytes."""
    rev = _run_git(repo, ["rev-list", "--objects", f"{base}..HEAD"])
    if rev.returncode != 0 or not rev.stdout.strip():
        return []
    cat = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "--batch-check=%(objecttype) %(objectname) %(objectsize) %(rest)"],
        input=rev.stdout,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    oversized: list[dict[str, Any]] = []
    for line in cat.stdout.splitlines():
        parts = line.split(" ", 3)
        if len(parts) < 3 or parts[0] != "blob":
            continue
        size = int(parts[2])
        if size > max_bytes:
            oversized.append({"sha": parts[1], "bytes": size, "path": parts[3] if len(parts) > 3 else ""})
    return sorted(oversized, key=lambda x: x["bytes"], reverse=True)


def scan_repo(repo: Path, base: str = "main", max_mb: int = 50) -> dict[str, Any]:
    """Scan staged files and unpushed commits for oversized blobs and secrets."""
    max_bytes = max_mb * 1024 * 1024
    staged_res = _run_git(repo, ["diff", "--cached", "--name-only"])
    staged_paths = [p for p in staged_res.stdout.splitlines() if p.strip()] if staged_res.returncode == 0 else []
    staged_report = scan_staged_paths(staged_paths, repo, max_bytes)
    unpushed_blobs = scan_unpushed_blobs(repo, base, max_bytes)
    issues = (
        len(staged_report["oversized_staged"])
        + len(staged_report["secret_filenames"])
        + len(staged_report["secret_content"])
        + len(unpushed_blobs)
    )
    return {
        "repo": str(repo.resolve()),
        "base": base,
        "max_mb": max_mb,
        "issues_found": issues,
        "unpushed_oversized_blobs": unpushed_blobs,
        **staged_report,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan git repo for oversized blobs and secret leaks.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_scan = sub.add_parser("scan", help="Scan staged files and unpushed commits")
    p_scan.add_argument("--repo", default=".")
    p_scan.add_argument("--base", default="main")
    p_scan.add_argument("--max-mb", type=int, default=50)
    p_scan.add_argument("--output", default="")

    args = parser.parse_args(argv)
    report = scan_repo(Path(args.repo), base=args.base, max_mb=args.max_mb)
    payload = json.dumps(report, indent=2)
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload, encoding="utf-8")
    print(payload)
    return 1 if report["issues_found"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
