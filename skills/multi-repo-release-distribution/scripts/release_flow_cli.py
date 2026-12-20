#!/usr/bin/env python3
"""Stdlib-only CLI for multi-repo cross-platform release & landing-page distribution.

Owns only the multi-repo distribution glue (delegating builds to
`cross-platform-installer` / `electron-desktop-ship` and >50 MB blob/secret
scanning to `repo-history-sanitizer`):
  - preflight: Check gh auth user, git-lfs availability, and stale .git/index.lock.
  - harvest: Collect labeled multi-source builds (--source cli=..., --source electron=...,
    --gh-run gui:owner/repo:id), compute SHA-256, and split >2 GiB files.
  - stage-publish: Route artifacts to GitHub Releases and/or a landing-repo Git LFS
    worktree, preserving component folders and avoiding Release asset name collisions.
  - verify-links: HEAD-check published URLs, verify web-publish binary pruning, and open PR.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

MIB = 1024 * 1024
GIB = 1024 * 1024 * 1024


def _run(cmd: list[str], cwd: Path | None = None) -> tuple[int, str, str]:
    """Run a subprocess and return (returncode, stdout, stderr)."""
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def _sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file in 4 MiB chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(4 * MIB)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _detect_gh_active_user() -> tuple[str | None, str]:
    """Inspect `gh auth status` output and return (active_user, raw_output)."""
    if not shutil.which("gh"):
        return None, "gh CLI not found on PATH"
    rc, out, err = _run(["gh", "auth", "status"])
    combined = "\n".join(part for part in (out, err) if part)
    if rc != 0 and not combined:
        return None, "gh auth status failed"
    blocks = combined.split("Logged in to ")
    for block in blocks[1:]:
        m = re.search(r"account\s+([^\s(]+)", block)
        if m and "Active account: true" in block:
            return m.group(1), combined
    m = re.search(r"account\s+([^\s(]+)", combined)
    return (m.group(1) if m else None), combined


def _write_json(path: Path | None, payload: dict[str, Any]) -> None:
    """Write JSON output to file (if given) and print summary to stdout."""
    text = json.dumps(payload, indent=2)
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
    print(text)


def cmd_preflight(args: argparse.Namespace) -> int:
    """Validate repo .git/index.lock, gh auth user, and git-lfs availability."""
    repos = [Path(p).resolve() for p in (args.repo or [])]
    if args.landing_repo:
        repos.append(Path(args.landing_repo).resolve())

    issues: list[str] = []
    warnings: list[str] = []
    locks: list[str] = []

    for repo in repos:
        lock_file = repo / ".git" / "index.lock"
        if lock_file.exists():
            locks.append(str(lock_file))
            issues.append(f"Stale git lock detected: {lock_file}")

    active_user, gh_raw = _detect_gh_active_user()
    if args.expected_gh_user and active_user != args.expected_gh_user:
        issues.append(
            f"gh active user is '{active_user}', expected '{args.expected_gh_user}'. "
            f"Run: gh auth switch --user {args.expected_gh_user}"
        )

    git_lfs_ok = False
    if shutil.which("git"):
        rc, _, _ = _run(["git", "lfs", "version"])
        git_lfs_ok = rc == 0
    if not git_lfs_ok:
        warnings.append("git-lfs CLI not detected on PATH (checked `git lfs version`).")

    result = {
        "ok": len(issues) == 0,
        "repos_checked": [str(r) for r in repos],
        "gh_active_user": active_user,
        "expected_gh_user": args.expected_gh_user,
        "git_lfs_available": git_lfs_ok,
        "locks_found": locks,
        "warnings": warnings,
        "issues": issues,
        "delegated_checks": [
            "Run repo-history-sanitizer (`repo_sanitize.py scan`) for >50 MB blob & secret scanning."
        ],
        "gh_status_excerpt": gh_raw.splitlines()[:6] if gh_raw else [],
    }
    _write_json(Path(args.output) if args.output else None, result)
    return 0 if result["ok"] else 1


def _split_file(src: Path, dest_dir: Path, chunk_bytes: int) -> list[dict[str, Any]]:
    """Split a large file into numbered parts and return part metadata."""
    parts: list[dict[str, Any]] = []
    idx = 0
    with src.open("rb") as fh:
        while True:
            data = fh.read(chunk_bytes)
            if not data:
                break
            part_name = f"{src.name}.part{idx:02d}"
            part_path = dest_dir / part_name
            part_path.write_bytes(data)
            parts.append(
                {
                    "name": part_name,
                    "path": str(part_path),
                    "bytes": len(data),
                    "sha256": _sha256_file(part_path),
                }
            )
            idx += 1
    return parts


def _parse_labeled_source(spec: str) -> tuple[str, Path]:
    """Parse `<component>=<path>` or plain `<path>` (defaults to component='core')."""
    if "=" in spec:
        label, raw_path = spec.split("=", 1)
        return label.strip(), Path(raw_path).resolve()
    return "core", Path(spec).resolve()


def _parse_gh_run_spec(spec: str) -> tuple[str, str, str]:
    """Parse `<component>:<owner/repo>:<run-id>` or `<owner/repo>:<run-id>`."""
    parts = spec.split(":")
    if len(parts) == 3:
        return parts[0].strip(), parts[1].strip(), parts[2].strip()
    if len(parts) == 2:
        return "core", parts[0].strip(), parts[1].strip()
    raise ValueError(f"Invalid --gh-run spec '{spec}'; expected <component>:<owner/repo>:<run-id>")


def _collect_source_dir(
    component: str,
    source_dir: Path,
    dest_dir: Path,
    split_threshold: int,
    chunk_bytes: int,
) -> list[dict[str, Any]]:
    """Harvest files from one labeled source directory into dest_dir/<component>/."""
    collected: list[dict[str, Any]] = []
    comp_dest = dest_dir / component
    for src in sorted(source_dir.rglob("*")):
        if not src.is_file():
            continue
        if src.name.endswith(".sha256") or src.name == "REASSEMBLE.md":
            continue
        rel = src.relative_to(source_dir)
        size = src.stat().st_size
        full_sha = _sha256_file(src)
        target_parent = comp_dest / rel.parent
        target_parent.mkdir(parents=True, exist_ok=True)

        sha_sidecar = target_parent / f"{src.name}.sha256"
        sha_sidecar.write_text(f"{full_sha}  {src.name}\n", encoding="utf-8")

        if size > split_threshold:
            parts = _split_file(src, target_parent, chunk_bytes)
            (target_parent / "REASSEMBLE.md").write_text(
                f"# Reassemble {src.name}\n\n"
                f"```bash\ncat {src.name}.part* > {src.name}\nsha256sum -c {src.name}.sha256\n```\n",
                encoding="utf-8",
            )
            collected.append(
                {
                    "component": component,
                    "name": src.name,
                    "rel_path": rel.as_posix(),
                    "bytes": size,
                    "sha256": full_sha,
                    "split": True,
                    "parts": parts,
                    "sha256_sidecar": str(sha_sidecar),
                }
            )
        else:
            copied = target_parent / src.name
            if src.resolve() != copied.resolve():
                shutil.copy2(src, copied)
            collected.append(
                {
                    "component": component,
                    "name": src.name,
                    "rel_path": rel.as_posix(),
                    "path": str(copied),
                    "bytes": size,
                    "sha256": full_sha,
                    "split": False,
                    "parts": [],
                    "sha256_sidecar": str(sha_sidecar),
                }
            )
    return collected


def cmd_harvest(args: argparse.Namespace) -> int:
    """Collect multi-source artifacts (CLI, GUI, Electron, media), hash, and split >2 GiB."""
    dest_dir = Path(args.dest_dir).resolve()
    dest_dir.mkdir(parents=True, exist_ok=True)

    sources: list[tuple[str, Path]] = []
    for raw in args.source or []:
        comp, path = _parse_labeled_source(raw)
        if not path.exists():
            print(f"ERROR: source directory not found for '{comp}': {path}", file=sys.stderr)
            return 2
        sources.append((comp, path))

    for raw_run in args.gh_run or []:
        try:
            comp, slug, run_id = _parse_gh_run_spec(raw_run)
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        dl_dir = dest_dir / "_gh_raw" / comp
        dl_dir.mkdir(parents=True, exist_ok=True)
        rc, out, err = _run(["gh", "run", "download", run_id, "-R", slug, "-D", str(dl_dir)])
        if rc != 0:
            print(f"ERROR: gh run download failed for {slug}#{run_id}: {err or out}", file=sys.stderr)
            return rc
        sources.append((comp, dl_dir))

    if not sources:
        print("ERROR: provide at least one --source or --gh-run", file=sys.stderr)
        return 2

    split_threshold = int(args.split_threshold_mb * MIB)
    chunk_bytes = int(args.chunk_mb * MIB)
    artifacts: list[dict[str, Any]] = []
    for comp, src_dir in sources:
        artifacts.extend(_collect_source_dir(comp, src_dir, dest_dir, split_threshold, chunk_bytes))

    manifest = {
        "dest_dir": str(dest_dir),
        "sources": [{"component": c, "path": str(p)} for c, p in sources],
        "artifact_count": len(artifacts),
        "artifacts": artifacts,
    }
    _write_json(Path(args.output) if args.output else None, manifest)
    return 0


def _route_artifact(item: dict[str, Any], mode: str, lfs_threshold_bytes: int) -> str:
    """Decide delivery target ('github-releases' or 'lfs-worktree') for an artifact."""
    if mode in ("github-releases", "lfs-worktree"):
        return mode
    if item.get("split") or int(item["bytes"]) > lfs_threshold_bytes:
        return "github-releases"
    return "lfs-worktree"


def _stage_release_asset(
    src_path: Path,
    asset_name: str,
    stage_dir: Path,
) -> Path:
    """Copy/alias a release file to its collision-safe asset name before upload."""
    if src_path.name == asset_name:
        return src_path
    stage_dir.mkdir(parents=True, exist_ok=True)
    aliased = stage_dir / asset_name
    shutil.copy2(src_path, aliased)
    return aliased


def cmd_stage_publish(args: argparse.Namespace) -> int:
    """Plan or execute publishing to GitHub Releases and/or a landing-repo Git LFS worktree."""
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    landing_repo = Path(args.landing_repo).resolve()
    lfs_threshold_bytes = int(args.lfs_threshold_mb * MIB)
    tag = args.version if args.version.startswith("v") else f"v{args.version}"

    items = manifest.get("artifacts", [])
    name_counts: dict[str, int] = {}
    for item in items:
        name_counts[item["name"]] = name_counts.get(item["name"], 0) + 1

    release_files: list[str] = []
    lfs_items: list[dict[str, Any]] = []
    published_entries: list[dict[str, Any]] = []
    alias_dir = Path(manifest.get("dest_dir", landing_repo / ".build")) / "_release_aliases"

    for item in items:
        comp = item.get("component", "core")
        target = _route_artifact(item, args.mode, lfs_threshold_bytes)
        if target == "github-releases":
            if not args.release_repo_slug:
                print(
                    "ERROR: --release-repo-slug is required when routing artifacts to github-releases",
                    file=sys.stderr,
                )
                return 2
            collides = name_counts.get(item["name"], 0) > 1
            prefix = f"{comp}-" if collides else ""
            if item.get("split"):
                for part in item["parts"]:
                    asset_name = f"{prefix}{part['name']}"
                    staged = _stage_release_asset(Path(part["path"]), asset_name, alias_dir)
                    release_files.append(str(staged))
                    published_entries.append(
                        {
                            "component": comp,
                            "name": asset_name,
                            "channel": "github-releases",
                            "bytes": part["bytes"],
                            "sha256": part["sha256"],
                            "url": f"https://github.com/{args.release_repo_slug}/releases/download/{tag}/{asset_name}",
                        }
                    )
                release_files.append(item["sha256_sidecar"])
            else:
                asset_name = f"{prefix}{item['name']}"
                staged = _stage_release_asset(Path(item["path"]), asset_name, alias_dir)
                release_files.append(str(staged))
                published_entries.append(
                    {
                        "component": comp,
                        "name": asset_name,
                        "channel": "github-releases",
                        "bytes": item["bytes"],
                        "sha256": item["sha256"],
                        "url": f"https://github.com/{args.release_repo_slug}/releases/download/{tag}/{asset_name}",
                    }
                )
        else:
            lfs_items.append(item)
            rel_dest = f"{args.lfs_subdir.strip('/')}/{comp}/{item['rel_path']}"
            landing_slug = args.landing_repo_slug or "<owner>/<landing-repo>"
            published_entries.append(
                {
                    "component": comp,
                    "name": item["name"],
                    "channel": "lfs-worktree",
                    "bytes": item["bytes"],
                    "sha256": item["sha256"],
                    "rel_path": rel_dest,
                    "url": f"https://media.githubusercontent.com/media/{landing_slug}/{args.base_branch}/{rel_dest}",
                }
            )

    commands: list[list[str]] = []
    if release_files:
        commands.append(
            ["gh", "release", "upload", tag, *release_files, "-R", args.release_repo_slug, "--clobber"]
        )
    if lfs_items and args.worktree_dir:
        wt_dir = str(Path(args.worktree_dir).resolve())
        commands.append(["git", "-C", str(landing_repo), "worktree", "add", wt_dir, "-B", args.branch])

    executed = False
    if args.execute:
        executed = True
        if release_files:
            _run(
                ["gh", "release", "create", tag, "-R", args.release_repo_slug, "--title", tag, "--notes", f"Release {tag}"]
            )
            rc, out, err = _run(
                ["gh", "release", "upload", tag, *release_files, "-R", args.release_repo_slug, "--clobber"]
            )
            if rc != 0:
                print(f"ERROR: gh release upload failed: {err or out}", file=sys.stderr)
                return rc

        if lfs_items:
            if not args.worktree_dir:
                print("ERROR: --worktree-dir is required with --execute for lfs-worktree items", file=sys.stderr)
                return 2
            wt_path = Path(args.worktree_dir).resolve()
            if not wt_path.exists():
                rc, out, err = _run(["git", "-C", str(landing_repo), "worktree", "add", str(wt_path), "-B", args.branch])
                if rc != 0:
                    print(f"ERROR: git worktree add failed: {err or out}", file=sys.stderr)
                    return rc
            for item in lfs_items:
                comp = item.get("component", "core")
                dst = wt_path / args.lfs_subdir.strip("/") / comp / item["rel_path"]
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item["path"], dst)
            _run(["git", "-C", str(wt_path), "add", args.lfs_subdir.strip("/")])
            _run(["git", "-C", str(wt_path), "commit", "-m", f"release({tag}): stage multi-component assets"])
            rc, out, err = _run(["git", "-C", str(wt_path), "push", "-u", "origin", args.branch])
            if rc != 0:
                print(f"ERROR: git push failed: {err or out}", file=sys.stderr)
                return rc

    plan = {
        "mode": args.mode,
        "version": tag,
        "executed": executed,
        "release_file_count": len(release_files),
        "lfs_item_count": len(lfs_items),
        "planned_commands": [" ".join(c) for c in commands],
        "published": published_entries,
    }
    _write_json(Path(args.output) if args.output else None, plan)
    return 0


def _head_check(url: str, timeout: int = 15) -> tuple[bool, int | None, int | None, str | None]:
    """Perform HTTP HEAD request; return (ok, status_code, content_length, error)."""
    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            cl_hdr = resp.headers.get("Content-Length")
            cl = int(cl_hdr) if cl_hdr and cl_hdr.isdigit() else None
            return (200 <= status < 300), status, cl, None
    except urllib.error.HTTPError as exc:
        return False, exc.code, None, str(exc)
    except Exception as exc:  # noqa: BLE001
        return False, None, None, str(exc)


def cmd_verify_links(args: argparse.Namespace) -> int:
    """HEAD-verify every published URL, check web-publish prune script, and optionally open PR."""
    data = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    entries = data.get("published", data.get("artifacts", []))

    results: list[dict[str, Any]] = []
    failures: list[str] = []

    for entry in entries:
        url = entry.get("url")
        if not url:
            continue
        ok, status, cl, err = _head_check(url)
        expected = entry.get("bytes")
        size_match = True
        if ok and expected is not None and cl is not None and cl != expected:
            size_match = False
            ok = False
            err = f"Content-Length {cl} != expected {expected}"
        if not ok:
            failures.append(f"{url} -> status={status} err={err}")
        results.append(
            {
                "component": entry.get("component"),
                "name": entry.get("name"),
                "url": url,
                "ok": ok,
                "status": status,
                "content_length": cl,
                "expected_bytes": expected,
                "size_match": size_match,
                "error": err,
            }
        )

    prune_ok = True
    prune_note = None
    if args.prune_script:
        prune_path = Path(args.prune_script).resolve()
        if not prune_path.exists():
            prune_ok = False
            prune_note = f"Missing prune script: {prune_path}"
            failures.append(prune_note)
        else:
            text = prune_path.read_text(encoding="utf-8", errors="replace")
            if "downloads" not in text:
                prune_ok = False
                prune_note = f"Prune script {prune_path} does not reference downloads directory"
                failures.append(prune_note)

    pr_url = None
    if args.open_pr and not failures:
        if not args.head_branch:
            print("ERROR: --head-branch is required with --open-pr", file=sys.stderr)
            return 2
        cmd = [
            "gh",
            "pr",
            "create",
            "--base",
            args.base_branch,
            "--head",
            args.head_branch,
            "--title",
            args.pr_title or f"release: promote {args.head_branch}",
            "--body",
            "Automated release promotion after HEAD verification passed.",
        ]
        rc, out, err = _run(cmd, cwd=Path(args.landing_repo).resolve() if args.landing_repo else None)
        if rc != 0:
            failures.append(f"gh pr create failed: {err or out}")
        else:
            pr_url = out

    report = {
        "ok": len(failures) == 0,
        "checked_count": len(results),
        "prune_ok": prune_ok,
        "prune_note": prune_note,
        "pr_url": pr_url,
        "results": results,
        "failures": failures,
    }
    _write_json(Path(args.output) if args.output else None, report)
    return 0 if report["ok"] else 1


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser for release_flow_cli."""
    parser = argparse.ArgumentParser(description="Multi-repo release & landing-page distribution CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_pre = sub.add_parser("preflight", help="Check .git/index.lock, gh auth, and git-lfs")
    p_pre.add_argument("--repo", action="append", help="Repo path to check (repeatable)")
    p_pre.add_argument("--landing-repo", help="Landing repo path to check")
    p_pre.add_argument("--expected-gh-user")
    p_pre.add_argument("--output")
    p_pre.set_defaults(func=cmd_preflight)

    p_har = sub.add_parser("harvest", help="Collect multi-source artifacts, hash, and split >2 GiB")
    p_har.add_argument(
        "--source",
        action="append",
        help="Labeled source dir `<component>=<path>` (e.g. cli=..., electron=..., gui=...)",
    )
    p_har.add_argument(
        "--gh-run",
        action="append",
        help="GitHub Actions run `<component>:<owner/repo>:<run-id>` (repeatable)",
    )
    p_har.add_argument("--dest-dir", required=True)
    p_har.add_argument("--split-threshold-mb", type=float, default=2000.0)
    p_har.add_argument("--chunk-mb", type=float, default=1000.0)
    p_har.add_argument("--output", required=True)
    p_har.set_defaults(func=cmd_harvest)

    p_stg = sub.add_parser("stage-publish", help="Stage/publish to GitHub Releases and/or LFS worktree")
    p_stg.add_argument("--mode", choices=["hybrid", "github-releases", "lfs-worktree"], default="hybrid")
    p_stg.add_argument("--manifest", required=True)
    p_stg.add_argument("--version", required=True)
    p_stg.add_argument("--landing-repo", required=True)
    p_stg.add_argument("--landing-repo-slug")
    p_stg.add_argument("--release-repo-slug")
    p_stg.add_argument("--worktree-dir")
    p_stg.add_argument("--branch", default="installers/release")
    p_stg.add_argument("--base-branch", default="main")
    p_stg.add_argument("--lfs-subdir", default="public/downloads")
    p_stg.add_argument("--lfs-threshold-mb", type=float, default=100.0)
    p_stg.add_argument("--execute", action="store_true")
    p_stg.add_argument("--output", required=True)
    p_stg.set_defaults(func=cmd_stage_publish)

    p_ver = sub.add_parser("verify-links", help="HEAD-check published URLs and optionally open PR")
    p_ver.add_argument("--manifest", required=True)
    p_ver.add_argument("--landing-repo")
    p_ver.add_argument("--prune-script")
    p_ver.add_argument("--open-pr", action="store_true")
    p_ver.add_argument("--base-branch", default="main")
    p_ver.add_argument("--head-branch")
    p_ver.add_argument("--pr-title")
    p_ver.add_argument("--output")
    p_ver.set_defaults(func=cmd_verify_links)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Entrypoint for release_flow_cli."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
