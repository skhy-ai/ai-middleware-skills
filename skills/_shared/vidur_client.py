#!/usr/bin/env python3
"""Thin open-source client shim for calling compiled Vidur skill engines locally."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional


def discover_vidur_url(start_dir: Optional[Path] = None) -> Optional[str]:
    """Discover the active local Vidur base URL from env or .aimiddleware_daemons.json."""
    env_url = os.environ.get("AIMIDDLEWARE_VIDUR_URL", "").strip()
    if env_url:
        return env_url.rstrip("/")

    search_roots = [start_dir or Path.cwd(), *(start_dir or Path.cwd()).parents, Path.home()]
    for root in search_roots:
        state_file = root / ".aimiddleware_daemons.json"
        if state_file.is_file():
            try:
                data = json.loads(state_file.read_text(encoding="utf-8"))
                port = int((data.get("ports") or {}).get("vidur", 8000))
                return f"http://127.0.0.1:{port}"
            except Exception:
                pass
    return "http://127.0.0.1:8000"


def _http_json(url: str, payload: Optional[Dict[str, Any]] = None, timeout: float = 15.0) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_via_vidur(
    slug: str,
    action: str,
    args: Optional[Dict[str, Any]] = None,
    repo: Optional[str] = None,
) -> Dict[str, Any]:
    """Invoke a compiled Vidur skill engine via local HTTP or fallback to aimiddleware CLI."""
    base_url = discover_vidur_url()
    if base_url:
        try:
            _http_json(f"{base_url}/health", timeout=1.5)
            return _http_json(
                f"{base_url}/api/v2/skills/{slug}/run",
                payload={"action": action, "args": args or {}, "repo": repo},
                timeout=120.0,
            )
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Vidur returned HTTP {exc.code}: {detail}") from exc
        except Exception:
            pass

    cli = shutil.which("aimiddleware")
    if cli:
        cmd = [cli, "skills", "exec", slug, "--action", action, "--args-json", json.dumps(args or {}), "--json"]
        if repo:
            cmd.extend(["--repo", repo])
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        if proc.returncode == 0:
            return json.loads(proc.stdout)
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or f"CLI exited {proc.returncode}")

    raise RuntimeError(
        "Local AI Middleware Vidur daemon / CLI not found. Install aimiddleware from https://aimiddleware.io "
        "or configure Remote MCP (https://mcp.aimiddleware.io/mcp)."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Thin client for local Vidur compiled skill engines.")
    parser.add_argument("slug", help="Skill slug (e.g. repo-history-sanitizer, llm-eval-probe-architect)")
    parser.add_argument("--action", required=True, help="Engine action name")
    parser.add_argument("--args-json", default="{}", help="JSON object of action arguments")
    parser.add_argument("--repo", default=None, help="Target repository path")
    args = parser.parse_args(argv)

    res = run_via_vidur(args.slug, args.action, json.loads(args.args_json), repo=args.repo)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
