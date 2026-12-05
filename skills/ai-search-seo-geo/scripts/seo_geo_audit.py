#!/usr/bin/env python3
"""Stdlib-only SEO & AI Search (GEO) repository auditor and llms.txt generator."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

AI_CRAWLERS = ("GPTBot", "OAI-SearchBot", "PerplexityBot", "ClaudeBot", "Google-Extended")
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", ".build", "__pycache__"}
TEXT_EXTS = {".html", ".htm", ".xml", ".txt", ".json", ".ts", ".tsx", ".js", ".jsx", ".md"}


def _find_public_file(repo: Path, filename: str) -> Path | None:
    for candidate in (repo / "public" / filename, repo / filename, repo / "static" / filename):
        if candidate.is_file():
            return candidate
    return None


def _iter_repo_files(repo: Path):
    for p in repo.rglob("*"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.is_file() and p.suffix.lower() in TEXT_EXTS:
            yield p


def audit_repo(repo: Path, stale_domains: list[str] | None = None) -> dict[str, Any]:
    """Audit a web repository for SEO, AI search (GEO) readiness, and stale domains."""
    findings: list[dict[str, str]] = []
    stale = [d.strip().lower() for d in (stale_domains or []) if d.strip()]

    robots_path = _find_public_file(repo, "robots.txt")
    if not robots_path:
        findings.append({"severity": "error", "check": "robots.txt", "message": "Missing robots.txt"})
    else:
        robots_txt = robots_path.read_text(encoding="utf-8", errors="ignore")
        if "sitemap:" not in robots_txt.lower():
            findings.append({"severity": "warning", "check": "robots.txt", "message": "robots.txt missing Sitemap directive"})
        missing_bots = [bot for bot in AI_CRAWLERS if bot.lower() not in robots_txt.lower()]
        if missing_bots:
            findings.append({
                "severity": "warning",
                "check": "ai-crawlers",
                "message": f"robots.txt does not explicitly mention AI crawlers: {', '.join(missing_bots)}",
            })

    if not _find_public_file(repo, "sitemap.xml"):
        findings.append({"severity": "warning", "check": "sitemap.xml", "message": "Missing sitemap.xml"})

    if not _find_public_file(repo, "llms.txt"):
        findings.append({"severity": "warning", "check": "llms.txt", "message": "Missing llms.txt for AI answer-engine discovery"})

    html_files = [p for p in _iter_repo_files(repo) if p.suffix.lower() in {".html", ".htm"}]
    for html_path in html_files:
        text = html_path.read_text(encoding="utf-8", errors="ignore")
        rel = str(html_path.relative_to(repo))
        if 'rel="canonical"' not in text and "rel='canonical'" not in text:
            findings.append({"severity": "warning", "check": "canonical", "message": f"{rel}: missing <link rel='canonical'>"})
        if 'name="description"' not in text and "name='description'" not in text:
            findings.append({"severity": "warning", "check": "meta-description", "message": f"{rel}: missing meta description"})
        if "application/ld+json" not in text:
            findings.append({"severity": "info", "check": "json-ld", "message": f"{rel}: no JSON-LD structured data block found"})
        else:
            for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', text, flags=re.S | re.I):
                try:
                    json.loads(block.strip())
                except json.JSONDecodeError as exc:
                    findings.append({"severity": "error", "check": "json-ld", "message": f"{rel}: invalid JSON-LD ({exc})"})

    if stale:
        for file_path in _iter_repo_files(repo):
            content = file_path.read_text(encoding="utf-8", errors="ignore").lower()
            for domain in stale:
                if domain in content:
                    findings.append({
                        "severity": "error",
                        "check": "stale-domain",
                        "message": f"{file_path.relative_to(repo)}: contains stale domain '{domain}'",
                    })

    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    return {
        "repo": str(repo.resolve()),
        "summary": {"errors": errors, "warnings": warnings, "total": len(findings)},
        "findings": findings,
    }


def generate_llms_txt(name: str, url: str, summary: str) -> str:
    """Render a clean llms.txt document."""
    clean_url = url.rstrip("/")
    return (
        f"# {name}\n\n"
        f"> {summary}\n\n"
        f"Canonical URL: {clean_url}\n\n"
        f"## Key Pages\n"
        f"- [Home]({clean_url}/)\n"
        f"- [Documentation]({clean_url}/docs)\n\n"
        f"## Machine-Readable Endpoints\n"
        f"- [Sitemap]({clean_url}/sitemap.xml)\n"
        f"- [Robots]({clean_url}/robots.txt)\n"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit SEO & AI Search (GEO) readiness.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_audit = sub.add_parser("audit", help="Audit a repository for SEO & GEO readiness")
    p_audit.add_argument("--repo", default=".", help="Repository path")
    p_audit.add_argument("--stale-domains", default="", help="Comma-separated legacy domains to flag")
    p_audit.add_argument("--output", default="", help="Optional JSON output file")

    p_llms = sub.add_parser("generate-llms", help="Generate a starter llms.txt file")
    p_llms.add_argument("--name", required=True)
    p_llms.add_argument("--url", required=True)
    p_llms.add_argument("--summary", required=True)
    p_llms.add_argument("--output", default="public/llms.txt")

    args = parser.parse_args(argv)
    if args.cmd == "audit":
        stale = [s for s in args.stale_domains.split(",") if s.strip()]
        report = audit_repo(Path(args.repo), stale_domains=stale)
        payload = json.dumps(report, indent=2)
        if args.output:
            out = Path(args.output)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(payload, encoding="utf-8")
        print(payload)
        return 1 if report["summary"]["errors"] > 0 else 0

    content = generate_llms_txt(args.name, args.url, args.summary)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
