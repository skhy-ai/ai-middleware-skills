#!/usr/bin/env python3
"""Stdlib-only Git repository sanitizer: detects oversized blobs, secret leaks, and .git/LFS bloat."""

from __future__ import annotations

import argparse
import json
import os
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


def resolve_repos(repos: list[str] | None = None, workspace: str | None = None) -> list[Path]:
    """Resolve target git repositories from explicit --repo flags and/or a --workspace root."""
    resolved: list[Path] = []
    seen: set[Path] = set()
    if workspace:
        ws = Path(workspace).resolve()
        if ws.is_dir():
            for child in sorted(ws.iterdir(), key=lambda p: p.name.lower()):
                if child.is_dir() and (child / ".git").exists():
                    c_res = child.resolve()
                    if c_res not in seen:
                        seen.add(c_res)
                        resolved.append(c_res)
    for r in repos or []:
        r_res = Path(r).resolve()
        if r_res not in seen:
            seen.add(r_res)
            resolved.append(r_res)
    if not resolved:
        resolved.append(Path(".").resolve())
    return resolved


def _dir_size_bytes(path: Path) -> tuple[int, int]:
    """Return (total_bytes, file_count) for a directory tree, or (0, 0) if absent."""
    if not path.exists():
        return 0, 0
    if path.is_file():
        return path.stat().st_size, 1
    total = 0
    count = 0
    for root, _, files in os.walk(path):
        for fname in files:
            fpath = Path(root) / fname
            try:
                total += fpath.stat().st_size
                count += 1
            except OSError:
                pass
    return total, count


def _parse_count_objects(repo: Path) -> dict[str, str | int]:
    """Run git count-objects -v and return parsed metrics."""
    res = _run_git(repo, ["count-objects", "-v"])
    if res.returncode != 0:
        return {}
    metrics: dict[str, str | int] = {}
    for line in res.stdout.splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        val = v.strip()
        metrics[k.strip()] = int(val) if val.isdigit() else val
    return metrics


def _parse_worktrees(repo: Path) -> list[dict[str, str]]:
    """Return worktree paths and branches from git worktree list --porcelain."""
    res = _run_git(repo, ["worktree", "list", "--porcelain"])
    if res.returncode != 0:
        return []
    worktrees: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for line in res.stdout.splitlines():
        if not line.strip():
            if current:
                worktrees.append(current)
                current = {}
            continue
        if line.startswith("worktree "):
            current["path"] = line[len("worktree ") :].strip()
        elif line.startswith("branch "):
            current["branch"] = line[len("branch ") :].strip()
    if current:
        worktrees.append(current)
    return worktrees


def _parse_lfs_prune_dry_run(repo: Path) -> dict[str, Any]:
    """Run git lfs prune --dry-run and summarize local vs prunable LFS objects."""
    if not (repo / ".git" / "lfs").exists():
        return {"lfs_present": False}
    res = _run_git(repo, ["lfs", "prune", "--dry-run"])
    output = (res.stdout + "\n" + res.stderr).strip()
    if res.returncode != 0:
        return {"lfs_present": True, "error": output}
    summary: dict[str, Any] = {"lfs_present": True, "raw": output}
    m_local = re.search(r"(\d+)\s+local objects,\s+(\d+)\s+retained", output)
    if m_local:
        summary["local_objects"] = int(m_local.group(1))
        summary["retained_objects"] = int(m_local.group(2))
    m_prune = re.search(r"(\d+)\s+files?\s+would be pruned\s+\(([^)]+)\)", output)
    if m_prune:
        summary["prunable_files"] = int(m_prune.group(1))
        summary["prunable_size"] = m_prune.group(2)
    else:
        summary["prunable_files"] = 0
        summary["prunable_size"] = "0 B"
    return summary


def audit_repo(repo: Path) -> dict[str, Any]:
    """Audit .git/objects, .git/lfs/objects, worktrees, and prunable LFS cache."""
    git_dir = repo / ".git"
    if git_dir.is_file():
        # Linked worktree: .git is a file pointing to gitdir
        text = git_dir.read_text(encoding="utf-8", errors="ignore").strip()
        if text.startswith("gitdir:"):
            git_dir = (repo / text.split(":", 1)[1].strip()).resolve()

    total_bytes, _ = _dir_size_bytes(git_dir)
    objects_bytes, _ = _dir_size_bytes(git_dir / "objects")
    lfs_bytes, lfs_files = _dir_size_bytes(git_dir / "lfs" / "objects")
    count_objects = _parse_count_objects(repo)
    worktrees = _parse_worktrees(repo)
    lfs_preview = _parse_lfs_prune_dry_run(repo)

    recommendations: list[str] = []
    if int(count_objects.get("count", 0)) > 500 or objects_bytes > 500 * 1024 * 1024:
        recommendations.append("Run cleanup (--execute --prune-now) to pack/prune loose .git/objects.")
    if lfs_preview.get("prunable_files", 0) > 0:
        recommendations.append("Run cleanup (--execute) to prune stale .git/lfs/objects.")
    if len(worktrees) > 1:
        recommendations.append("Multiple git worktrees active; retiring old release worktrees frees retained LFS objects.")

    return {
        "repo": str(repo.resolve()),
        "git_dir": str(git_dir),
        "total_git_bytes": total_bytes,
        "total_git_mb": round(total_bytes / (1024 * 1024), 2),
        "objects_mb": round(objects_bytes / (1024 * 1024), 2),
        "lfs_objects_mb": round(lfs_bytes / (1024 * 1024), 2),
        "lfs_cached_files": lfs_files,
        "count_objects": count_objects,
        "worktrees": worktrees,
        "lfs_prune_preview": lfs_preview,
        "recommendations": recommendations,
    }


def cleanup_repo(repo: Path, execute: bool = False, prune_now: bool = False) -> dict[str, Any]:
    """Safely prune stale LFS cache and garbage-collect .git/objects without rewriting history."""
    before = audit_repo(repo)
    commands: list[list[str]] = []
    if (Path(before["git_dir"]) / "lfs").exists():
        commands.append(["lfs", "prune"])
    if prune_now:
        commands.append(["reflog", "expire", "--expire=now", "--all"])
        commands.append(["gc", "--prune=now"])
    else:
        commands.append(["gc"])

    if not execute:
        return {
            "repo": str(repo.resolve()),
            "mode": "dry-run",
            "prune_now": prune_now,
            "planned_commands": [f"git {' '.join(cmd)}" for cmd in commands],
            "before": before,
        }

    results: list[dict[str, Any]] = []
    for cmd in commands:
        res = _run_git(repo, cmd)
        results.append({
            "command": f"git {' '.join(cmd)}",
            "returncode": res.returncode,
            "stdout": res.stdout.strip(),
            "stderr": res.stderr.strip(),
        })

    after = audit_repo(repo)
    reclaimed = max(0, before["total_git_bytes"] - after["total_git_bytes"])
    return {
        "repo": str(repo.resolve()),
        "mode": "executed",
        "prune_now": prune_now,
        "command_results": results,
        "reclaimed_bytes": reclaimed,
        "reclaimed_mb": round(reclaimed / (1024 * 1024), 2),
        "before": before,
        "after": after,
    }


def harden_lfs_repo(repo: Path, prune_offset_days: int = 1, dry_run: bool = False) -> dict[str, Any]:
    """Configure tight local Git LFS retention settings in .git/config."""
    settings = {
        "lfs.pruneoffsetdays": str(prune_offset_days),
        "lfs.fetchrecentrefsdays": "0",
        "lfs.fetchrecentcommitsdays": "0",
    }
    if dry_run:
        return {"repo": str(repo.resolve()), "mode": "dry-run", "settings": settings}

    applied: dict[str, int] = {}
    for key, value in settings.items():
        res = _run_git(repo, ["config", "--local", key, value])
        applied[key] = res.returncode
    return {"repo": str(repo.resolve()), "mode": "applied", "settings": settings, "returncodes": applied}


def _write_output(payload: str, output_path: str) -> None:
    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan git repo for oversized blobs, secret leaks, and .git/LFS bloat.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_scan = sub.add_parser("scan", help="Scan staged files and unpushed commits")
    p_scan.add_argument("--repo", default=".")
    p_scan.add_argument("--base", default="main")
    p_scan.add_argument("--max-mb", type=int, default=50)
    p_scan.add_argument("--output", default="")

    p_audit = sub.add_parser("audit", help="Audit .git/objects and .git/lfs/objects bloat")
    p_audit.add_argument("--repo", action="append", default=[])
    p_audit.add_argument("--workspace", default="")
    p_audit.add_argument("--output", default="")

    p_clean = sub.add_parser("cleanup", help="Prune stale LFS objects and run git gc (dry-run by default)")
    p_clean.add_argument("--repo", action="append", default=[])
    p_clean.add_argument("--workspace", default="")
    p_clean.add_argument("--execute", action="store_true")
    p_clean.add_argument("--prune-now", action="store_true")
    p_clean.add_argument("--output", default="")

    p_harden = sub.add_parser("harden-lfs", help="Configure local Git LFS retention settings")
    p_harden.add_argument("--repo", action="append", default=[])
    p_harden.add_argument("--workspace", default="")
    p_harden.add_argument("--prune-offset-days", type=int, default=1)
    p_harden.add_argument("--dry-run", action="store_true")
    p_harden.add_argument("--output", default="")

    args = parser.parse_args(argv)
    if args.cmd == "scan":
        report = scan_repo(Path(args.repo), base=args.base, max_mb=args.max_mb)
        payload = json.dumps(report, indent=2)
        _write_output(payload, args.output)
        print(payload)
        return 1 if report["issues_found"] > 0 else 0

    targets = resolve_repos(args.repo, args.workspace or None)
    if args.cmd == "audit":
        results = [audit_repo(r) for r in targets]
    elif args.cmd == "cleanup":
        results = [cleanup_repo(r, execute=args.execute, prune_now=args.prune_now) for r in targets]
    else:
        results = [harden_lfs_repo(r, prune_offset_days=args.prune_offset_days, dry_run=args.dry_run) for r in targets]

    payload = json.dumps({"repos": results}, indent=2)
    _write_output(payload, args.output)
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
