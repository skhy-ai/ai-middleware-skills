#!/usr/bin/env python3
"""
Universal Repository Scanner for demo-video-creator (v2.0).
Relies on arch-graph-suite (docs/architecture/graph.json & ARCHITECTURE.md)
for up-to-date, checksum-synced file discovery instead of expensive full-repo
directory walks. Fails loudly if arch_graph.py or graph.json cannot be synced.
Outputs scan_report.json (plus an editable browser_steps_draft list).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


IGNORE_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next", ".output", "target"}


def resolve_target(target: str) -> Tuple[Path, bool]:
    """Returns (local_path, is_temp_clone)."""
    if target.startswith(("http://", "https://", "git@")):
        tmp_dir = Path(tempfile.mkdtemp(prefix="demo_scan_"))
        res = subprocess.run(
            ["git", "clone", "--depth", "1", target, str(tmp_dir)],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            raise RuntimeError(f"git clone failed for {target}: {res.stderr.strip()}")
        return tmp_dir, True
    p = Path(target).expanduser().resolve()
    if not p.exists():
        raise FileNotFoundError(f"Target path does not exist: {p}")
    return p, False


def _parse_pyproject_scripts(text: str) -> List[str]:
    try:
        import tomllib
        data = tomllib.loads(text)
        return list(((data.get("project") or {}).get("scripts") or {}).keys())
    except Exception:
        m = re.search(r"\[project\.scripts\](.*?)(?:\n\[|\Z)", text, re.DOTALL)
        if not m:
            return []
        return re.findall(r"^\s*([A-Za-z0-9_.-]+)\s*=", m.group(1), re.MULTILINE)


def _detect_web_port(scripts: Dict[str, str], root: Path) -> int:
    joined = " ".join(scripts.values()).lower()
    port_match = re.search(r"--port(?:=|\s+)(\d{2,5})", joined)
    if port_match:
        return int(port_match.group(1))
    if "vite" in joined:
        return 5173
    if "astro" in joined:
        return 4321
    if "next" in joined or "react-scripts" in joined:
        return 3000
    vite_cfg = root / "vite.config.ts"
    if vite_cfg.exists():
        m = re.search(r"port\s*:\s*(\d{2,5})", vite_cfg.read_text(encoding="utf-8", errors="ignore"))
        if m:
            return int(m.group(1))
    return 5173


def _extract_playwright_steps(spec_path: Path, rel_path: str) -> List[Dict[str, str]]:
    text = spec_path.read_text(encoding="utf-8", errors="ignore")
    steps: List[Dict[str, str]] = []
    for m in re.finditer(r"page\.(goto|click|fill)\((['\"`])(.*?)\2", text):
        steps.append({"spec": rel_path, "action": m.group(1), "target": m.group(3).strip()})
        if len(steps) >= 12:
            break
    return steps


def _resolve_arch_graph_script(explicit_path: Optional[str] = None) -> Path:
    """Locate arch_graph.py from explicit flag, sibling suite skill, or installed plugin."""
    if explicit_path:
        p = Path(explicit_path).expanduser().resolve()
        if p.is_file():
            return p
        raise FileNotFoundError(
            f"arch-graph-suite dependency missing: explicit --arch-graph-script not found: {p}"
        )

    candidates: List[Path] = [
        # Sibling inside plugins/arch-graph-suite/skills/demo-video-creator/scripts/scan_repo.py
        Path(__file__).resolve().parent.parent.parent / "arch-graph-planner" / "scripts" / "arch_graph.py",
        # Installed Antigravity plugin location
        Path.home() / ".gemini" / "config" / "plugins" / "arch-graph-suite" / "skills" / "arch-graph-planner" / "scripts" / "arch_graph.py",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    tried = ", ".join(str(c) for c in candidates)
    raise FileNotFoundError(
        f"arch-graph-suite dependency missing: could not locate arch_graph.py (tried: {tried})"
    )


def _sync_or_build_graph(root: Path, arch_graph_script: Path) -> Tuple[Dict[str, Any], str]:
    """Run checksum-based sync if graph.json exists, or build if missing. Fails loudly."""
    arch_dir = root / "docs" / "architecture"
    graph_path = arch_dir / "graph.json"
    uv_bin = shutil.which("uv")
    if not uv_bin:
        raise RuntimeError("`uv` executable not found on PATH; required to run arch_graph.py.")

    action = "sync" if graph_path.is_file() else "build"
    cmd = [
        uv_bin, "run", "--no-project", str(arch_graph_script), action,
        "--repo", ".",
        "--output", "docs/architecture/graph.json",
        "--arch-doc", "docs/architecture/ARCHITECTURE.md",
        "--flows-doc", "docs/architecture/FLOWS.md",
        "--html", "docs/architecture/explorer.html",
    ]

    res = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True)
    if res.returncode != 0:
        detail = (res.stderr or res.stdout or "unknown error").strip()
        raise RuntimeError(f"arch_graph.py {action} failed (exit {res.returncode}): {detail}")
    if not graph_path.is_file():
        raise FileNotFoundError(f"arch_graph.py {action} completed but {graph_path} was not created.")

    try:
        data = json.loads(graph_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise RuntimeError(f"Failed to parse {graph_path}: {exc}") from exc
    if not isinstance(data.get("modules"), dict):
        raise RuntimeError(f"Invalid graph.json format in {graph_path}: missing 'modules' dictionary.")
    return data, action


def _extract_routes_and_forms_from_files(root: Path, tracked_files: List[str]) -> Dict[str, Any]:
    """Extracts React/Next/Vue route paths and form field hints from graph-tracked files."""
    routes: set[str] = set()
    form_hints: List[str] = []
    for rel in tracked_files:
        if not rel.endswith((".tsx", ".ts", ".jsx", ".js", ".vue", ".html")):
            continue
        fpath = root / rel
        if not fpath.is_file():
            continue
        text = fpath.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"<Route[^>]+path\s*=\s*['\"]([^'\"]+)['\"]", text):
            routes.add(m.group(1))
        for m in re.finditer(r"placeholder\s*=\s*['\"]([^'\"]{2,40})['\"]", text):
            if m.group(1) not in form_hints:
                form_hints.append(m.group(1))
        if len(routes) >= 25 and len(form_hints) >= 20:
            break
    return {"discovered_routes": sorted(routes), "form_field_hints": form_hints[:20]}


def _read_architecture_context(root: Path) -> Dict[str, Any]:
    """Read ARCHITECTURE.md and FLOWS.md generated by arch-graph-suite for scene planning."""
    arch_doc = root / "docs" / "architecture" / "ARCHITECTURE.md"
    flows_doc = root / "docs" / "architecture" / "FLOWS.md"
    headings: List[str] = []
    flows_preview: List[str] = []
    if arch_doc.is_file():
        for line in arch_doc.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s.startswith(("# ", "## ", "### ")):
                headings.append(s.lstrip("# ").strip())
                if len(headings) >= 20:
                    break
    if flows_doc.is_file():
        for line in flows_doc.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s.startswith(("## ", "### ", "- ")):
                flows_preview.append(s)
                if len(flows_preview) >= 20:
                    break
    return {
        "architecture_doc": "docs/architecture/ARCHITECTURE.md" if arch_doc.is_file() else None,
        "flows_doc": "docs/architecture/FLOWS.md" if flows_doc.is_file() else None,
        "headings": headings,
        "flows_preview": flows_preview,
    }


def _draft_browser_steps(
    extracted: List[Dict[str, str]],
    base_url: Optional[str],
    frameworks: List[str],
    openapi_specs: List[str],
) -> List[Dict[str, Any]]:
    steps: List[Dict[str, Any]] = []
    for item in extracted[:8]:
        act = item.get("action")
        tgt = item.get("target", "")
        if act == "goto":
            url = tgt if tgt.startswith("http") else (f"{base_url.rstrip('/')}{tgt}" if base_url else tgt)
            steps.append({"action": "goto", "url": url, "caption": f"Navigate to {tgt}", "waitMs": 1400})
        elif act == "click":
            steps.append({"action": "click", "selector": tgt, "caption": f"Click {tgt}", "waitMs": 1200})
        elif act == "fill":
            steps.append({"action": "fill", "selector": tgt, "value": "demo", "caption": f"Fill {tgt}", "waitMs": 1000})
    if not steps and base_url:
        if "fastapi" in frameworks or openapi_specs:
            steps.append({"action": "goto", "url": f"{base_url.rstrip('/')}/docs", "caption": "Interactive OpenAPI / Swagger UI", "waitMs": 1800, "screenshotName": "swagger-docs.png"})
        else:
            steps.append({"action": "scroll", "y": 480, "caption": "Explore main interface", "waitMs": 1500, "screenshotName": "overview.png"})
    return steps


def list_tree_from_paths(tracked_files: List[str], shallow_files: List[str], max_depth: int = 2) -> List[str]:
    """Build a bounded depth<=max_depth directory tree from graph-tracked & manifest paths."""
    entries: set[str] = set()
    for rel in [*tracked_files, *shallow_files]:
        parts = Path(rel).parts
        if not parts:
            continue
        for idx in range(min(len(parts) - 1, max_depth)):
            entries.add("/".join(parts[: idx + 1]) + "/")
        if len(parts) <= max_depth + 1:
            entries.add(rel)
    return sorted(entries)[:250]


def _collect_shallow_manifest_files(root: Path, sub_apps: List[str]) -> List[Path]:
    """Collect manifests, docs, and config files from shallow roots without full-repo os.walk."""
    candidate_dirs: List[Path] = [root]
    for sub in sub_apps:
        candidate_dirs.append(root / sub)
    for extra in ("docs", "docs/architecture", "tests", "tests/e2e", "e2e", "cmd"):
        edir = root / extra
        if edir.is_dir():
            candidate_dirs.append(edir)
            if extra == "cmd":
                for child in sorted(edir.iterdir()):
                    if child.is_dir():
                        candidate_dirs.append(child)

    seen: set[Path] = set()
    files: List[Path] = []
    for d in candidate_dirs:
        if not d.is_dir():
            continue
        for item in sorted(d.iterdir()):
            if item.is_file() and item not in seen:
                seen.add(item)
                files.append(item)
    return files


def scan_repo(root: Path, target_label: str, arch_graph_script: Optional[str] = None) -> Dict[str, Any]:
    script_path = _resolve_arch_graph_script(arch_graph_script)
    graph_data, graph_action = _sync_or_build_graph(root, script_path)
    tracked_files = sorted(
        rel for rel in graph_data["modules"].keys() if (root / rel).is_file()
    )

    docs: List[str] = []
    playwright_configs: List[str] = []
    playwright_specs: List[str] = []
    extracted_steps: List[Dict[str, str]] = []
    cli_entrypoints: List[Dict[str, Any]] = []
    web_scripts: Dict[str, str] = {}
    ecosystems: set[str] = set()
    frameworks: set[str] = set()
    openapi_specs: List[str] = []
    electron_entries: List[str] = []
    build_files: List[str] = []
    sub_apps: List[str] = []
    detected_port: Optional[int] = None

    for monorepo_dir in ("packages", "apps", "services"):
        mdir = root / monorepo_dir
        if mdir.is_dir():
            for child in sorted(mdir.iterdir()):
                if child.is_dir() and not child.name.startswith("."):
                    sub_apps.append(f"{monorepo_dir}/{child.name}")

    # 1. Inspect graph-tracked source files (no full-repo os.walk)
    for rel in tracked_files:
        fpath = root / rel
        fname = fpath.name
        lower = fname.lower()
        if lower.endswith((".spec.ts", ".spec.js", ".spec.mjs")):
            playwright_specs.append(rel)
            extracted_steps.extend(_extract_playwright_steps(fpath, rel))
        if fname == "manage.py":
            ecosystems.add("python")
            frameworks.add("django")
            detected_port = detected_port or 8000
            web_scripts[f"{rel}:runserver"] = "python manage.py runserver"

    # 2. Inspect shallow manifest/config/doc files
    shallow_paths = _collect_shallow_manifest_files(root, sub_apps)
    shallow_rels: List[str] = []
    for fpath in shallow_paths:
        rel = fpath.relative_to(root).as_posix()
        shallow_rels.append(rel)
        fname = fpath.name
        lower = fname.lower()

        if lower.startswith("readme") or (rel.startswith("docs/") and lower.endswith(".md")):
            docs.append(rel)
        if lower.startswith("playwright.config"):
            playwright_configs.append(rel)
        if lower.endswith((".spec.ts", ".spec.js", ".spec.mjs")) and rel not in playwright_specs:
            playwright_specs.append(rel)
            extracted_steps.extend(_extract_playwright_steps(fpath, rel))
        if lower in ("openapi.json", "openapi.yaml", "openapi.yml", "swagger.json"):
            openapi_specs.append(rel)
            frameworks.add("openapi")
        if lower in ("makefile", "justfile", "docker-compose.yml", "docker-compose.yaml", "compose.yaml"):
            build_files.append(rel)

        if fname == "go.mod":
            ecosystems.add("go")
            if (fpath.parent / "cmd").is_dir():
                for cmd_dir in sorted((fpath.parent / "cmd").iterdir()):
                    if cmd_dir.is_dir():
                        cli_entrypoints.append({"source": rel, "type": "go_cmd", "commands": [f"go run ./cmd/{cmd_dir.name}"]})
        elif fname == "Cargo.toml":
            ecosystems.add("rust")
            txt = fpath.read_text(encoding="utf-8", errors="ignore")
            if "tauri" in txt.lower():
                frameworks.add("tauri")
            elif "[[bin]]" in txt or (fpath.parent / "src" / "main.rs").exists():
                cli_entrypoints.append({"source": rel, "type": "rust_bin", "commands": ["cargo run -- --help"]})
        elif lower in ("pom.xml", "build.gradle", "build.gradle.kts"):
            ecosystems.add("jvm")

        if fname == "package.json":
            ecosystems.add("node")
            try:
                pkg = json.loads(fpath.read_text(encoding="utf-8", errors="ignore"))
                deps = {**(pkg.get("dependencies") or {}), **(pkg.get("devDependencies") or {})}
                if "electron" in deps and pkg.get("main"):
                    frameworks.add("electron")
                    electron_entries.append(str((fpath.parent / pkg["main"]).relative_to(root).as_posix()))
                scripts = pkg.get("scripts") or {}
                relevant = {k: str(scripts[k]) for k in ("dev", "start", "preview", "build") if k in scripts}
                for k, v in relevant.items():
                    web_scripts[f"{rel}:{k}"] = v
                if relevant and detected_port is None:
                    detected_port = _detect_web_port(relevant, fpath.parent)
                if isinstance(pkg.get("bin"), (str, dict)):
                    cli_entrypoints.append({"source": rel, "type": "node_bin", "commands": pkg["bin"]})
            except Exception:
                pass

        if fname in ("pyproject.toml", "requirements.txt"):
            ecosystems.add("python")
            text = fpath.read_text(encoding="utf-8", errors="ignore")
            low_text = text.lower()
            for fw, port in (("fastapi", 8000), ("streamlit", 8501), ("gradio", 7860), ("flask", 5000)):
                if fw in low_text:
                    frameworks.add(fw)
                    detected_port = detected_port or port
            if "typer" in low_text or "click" in low_text:
                frameworks.add("python_cli")
            if fname == "pyproject.toml":
                cmds = _parse_pyproject_scripts(text)
                if cmds:
                    cli_entrypoints.append({"source": rel, "type": "python_console_scripts", "commands": cmds})

    has_cli = bool(cli_entrypoints) or (root / "cli.py").exists() or "python_cli" in frameworks
    has_web = bool(web_scripts) or bool(playwright_specs) or bool(openapi_specs) or bool(
        frameworks & {"fastapi", "flask", "django", "streamlit", "gradio", "electron", "tauri"}
    )
    if has_cli and has_web:
        app_type = "hybrid"
    elif has_cli:
        app_type = "cli"
    elif "electron" in frameworks or "tauri" in frameworks:
        app_type = "desktop"
    elif has_web:
        app_type = "web"
    elif openapi_specs:
        app_type = "api"
    else:
        app_type = "unknown"

    proposed_scenes: List[Dict[str, Any]] = []
    if has_cli:
        first_cmd = None
        for entry in cli_entrypoints:
            cmds = entry.get("commands")
            if isinstance(cmds, list) and cmds:
                c = cmds[0]
                first_cmd = c if "--help" in c else f"{c} --help"
                break
        proposed_scenes.append({
            "id": "cli-help",
            "category": "cli",
            "title": "CLI Help & Commands",
            "command": first_cmd or ("python -m cli --help" if (root / "cli.py").exists() else "--help"),
            "summary": "Overview of available CLI subcommands.",
        })

    base_url = f"http://localhost:{detected_port or 5173}" if has_web else None
    if has_web:
        proposed_scenes.append({
            "id": "web-home",
            "category": "web",
            "title": "Web / API Walkthrough",
            "url": f"{base_url}/docs" if ("fastapi" in frameworks or openapi_specs) and not web_scripts else base_url,
            "summary": "Main application or interactive OpenAPI documentation view.",
        })

    browser_steps_draft = _draft_browser_steps(
        extracted_steps,
        base_url=base_url,
        frameworks=sorted(frameworks),
        openapi_specs=openapi_specs,
    )

    code_hints = _extract_routes_and_forms_from_files(root, tracked_files)
    arch_context = _read_architecture_context(root)
    if not playwright_specs and arch_context.get("architecture_doc"):
        proposed_scenes.append({
            "id": "architecture-walkthrough",
            "category": "architecture",
            "title": "Architecture-Guided Walkthrough",
            "source": arch_context["architecture_doc"],
            "summary": "No Playwright specs found; use ARCHITECTURE.md / FLOWS.md to guide demo scenes.",
        })

    return {
        "target": target_label,
        "local_root": str(root),
        "graph_source": "docs/architecture/graph.json",
        "graph_action": graph_action,
        "tracked_file_count": len(tracked_files),
        "tracked_files": tracked_files,
        "architecture_context": arch_context,
        "app_type": app_type,
        "ecosystems": sorted(ecosystems),
        "frameworks": sorted(frameworks),
        "detected_web_port": detected_port,
        "discovered_routes": code_hints["discovered_routes"],
        "form_field_hints": code_hints["form_field_hints"],
        "sub_apps": sub_apps,
        "directory_tree": list_tree_from_paths(tracked_files, shallow_rels, max_depth=2),
        "docs": sorted(docs),
        "build_files": sorted(build_files),
        "cli_entrypoints": cli_entrypoints,
        "web_scripts": web_scripts,
        "openapi_specs": sorted(openapi_specs),
        "electron_entries": sorted(electron_entries),
        "playwright_configs": sorted(playwright_configs),
        "playwright_specs": sorted(playwright_specs),
        "extracted_playwright_steps": extracted_steps[:30],
        "browser_steps_draft": browser_steps_draft,
        "proposed_scenes": proposed_scenes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan a local repo or GitHub URL for demo video generation.")
    parser.add_argument("--target", required=True, help="Local directory path or GitHub repository URL")
    parser.add_argument("--output", required=True, help="Path to write scan_report.json")
    parser.add_argument("--keep-clone", action="store_true", help="Keep cloned GitHub temp directory instead of cleaning up")
    parser.add_argument("--arch-graph-script", help="Optional explicit path to arch-graph-planner/scripts/arch_graph.py")
    args = parser.parse_args()

    local_root, is_temp = resolve_target(args.target)
    try:
        report = scan_repo(local_root, args.target, arch_graph_script=args.arch_graph_script)
        if is_temp and not args.keep_clone:
            report["temp_clone_cleaned"] = True
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Scan complete ({report['app_type']}, graph={report['graph_action']}, files={report['tracked_file_count']}). Report written to: {out_path}")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        if is_temp and not args.keep_clone:
            shutil.rmtree(local_root, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
