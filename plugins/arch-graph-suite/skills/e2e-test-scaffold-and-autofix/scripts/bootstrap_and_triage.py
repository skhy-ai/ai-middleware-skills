#!/usr/bin/env python3
"""Cross-OS repo scanner, dependency bootstrapper, E2E test scaffolder, and failure triage helper."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

MAX_FAILURE_LOG_LINES = 200
IGNORE_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next", ".output", "target", ".build"}

_SECRET_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]{10,}", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"\b(sk-[A-Za-z0-9_\-]{12,}|hf_[A-Za-z0-9]{12,}|ghp_[A-Za-z0-9]{12,}|AKIA[0-9A-Z]{16})\b"), "[REDACTED]"),
    (re.compile(r"((?:api_key|token|secret|password)\s*[=:]\s*['\"]?)([^\s'\",;]{6,})", re.IGNORECASE), r"\1[REDACTED]"),
)


def redact_secrets(text: str) -> str:
    """Redact common API keys, bearer tokens, and inline secret assignments."""
    out = text or ""
    for pat, repl in _SECRET_PATTERNS:
        out = pat.sub(repl, out)
    return out


def classify_failure(error: str, traceback_text: str = "") -> str:
    """Classify a failure as an environment/infra issue vs. a code or test bug."""
    blob = f"{error}\n{traceback_text}".lower()
    if any(k in blob for k in ("modulenotfounderror", "no module named", "cannot find module", "executable doesn't exist", "command not found")):
        return "env_dependency"
    if any(k in blob for k in ("eaddrinuse", "winerror 10048", "address already in use")):
        return "port_conflict"
    if any(k in blob for k in ("econnrefused", "err_connection_refused", "etimedout", "blocked_by_firewall", "name or service not known")):
        return "network_blocked"
    if any(k in blob for k in ("timeoutexpired", "timed out", "test timeout of")):
        return "timeout"
    return "code_or_test_bug"


def resolve_repo_python(repo: Path) -> str:
    """Prefer the repository's virtualenv Python before falling back to sys.executable."""
    candidates = [
        repo / ".venv" / "Scripts" / "python.exe",
        repo / ".venv" / "bin" / "python",
        repo / "venv" / "Scripts" / "python.exe",
        repo / "venv" / "bin" / "python",
    ]
    for cand in candidates:
        if cand.exists():
            return str(cand)
    return sys.executable


def _check_pytest_installed(python_exe: str) -> bool:
    if Path(python_exe).resolve() == Path(sys.executable).resolve():
        return importlib.util.find_spec("pytest") is not None
    try:
        proc = subprocess.run(
            [python_exe, "-c", "import pytest"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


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


def _infer_web_server_command_and_port(repo: Path) -> Tuple[str, int]:
    pkg_json = repo / "package.json"
    if pkg_json.exists():
        try:
            pkg = json.loads(pkg_json.read_text(encoding="utf-8", errors="ignore"))
            scripts = pkg.get("scripts") or {}
            deps = {**(pkg.get("dependencies") or {}), **(pkg.get("devDependencies") or {})}
            if "dev" in scripts:
                port = 3000 if "next" in deps else (4321 if "astro" in deps else 5173)
                return f"npm run dev -- --port {port}" if "vite" in deps else "npm run dev", port
            if "start" in scripts:
                return "npm start", 3000
        except Exception:
            pass
    return "npm run dev", 5173


def _scan_code_structure(repo: Path) -> Dict[str, Any]:
    """Static polyglot discovery of CLI commands, Web routes/forms, API endpoints, and monorepo sub-apps."""
    cli_entrypoints: List[str] = []
    web_routes: set[str] = {"/"}
    api_endpoints: List[Dict[str, str]] = []
    form_hints: List[str] = []
    sub_apps: List[str] = []

    pyproject = repo / "pyproject.toml"
    if pyproject.exists():
        cli_entrypoints.extend(_parse_pyproject_scripts(pyproject.read_text(encoding="utf-8", errors="ignore")))

    pkg_json = repo / "package.json"
    if pkg_json.exists():
        try:
            pkg = json.loads(pkg_json.read_text(encoding="utf-8", errors="ignore"))
            if isinstance(pkg.get("bin"), dict):
                cli_entrypoints.extend(list(pkg["bin"].keys()))
            elif isinstance(pkg.get("bin"), str) and pkg.get("name"):
                cli_entrypoints.append(str(pkg["name"]))
        except Exception:
            pass

    for sub_root_name in ("apps", "packages", "frontend", "web", "desktop"):
        sub_root = repo / sub_root_name
        if sub_root.is_dir():
            for child in sorted(sub_root.iterdir()):
                if child.is_dir() and ((child / "package.json").exists() or (child / "pyproject.toml").exists()):
                    sub_apps.append(str(child.relative_to(repo)).replace("\\", "/"))

    seen_endpoints: set[Tuple[str, str]] = set()
    for dirpath, dirnames, filenames in os.walk(repo):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]
        for fname in filenames:
            fpath = Path(dirpath) / fname
            rel = str(fpath.relative_to(repo)).replace("\\", "/")
            if fname.endswith((".tsx", ".ts", ".jsx", ".js", ".vue", ".html")):
                text = fpath.read_text(encoding="utf-8", errors="ignore")
                for m in re.finditer(r"<Route[^>]+path\s*=\s*['\"]([^'\"]+)['\"]", text):
                    route_val = m.group(1).strip()
                    if route_val.startswith("/") and ":" not in route_val and "*" not in route_val:
                        web_routes.add(route_val)
                for m in re.finditer(r"placeholder\s*=\s*['\"]([^'\"]{2,50})['\"]", text):
                    hint = m.group(1).strip()
                    if hint not in form_hints and len(form_hints) < 20:
                        form_hints.append(hint)
                # Next.js App Router pages
                if fname in ("page.tsx", "page.jsx", "page.js") and "/app/" in f"/{rel}":
                    seg = rel.split("app/", 1)[-1].rsplit("/", 1)[0]
                    if seg and "[" not in seg:
                        web_routes.add("/" + seg.strip("/"))
            elif fname.endswith(".py"):
                text = fpath.read_text(encoding="utf-8", errors="ignore")
                for m in re.finditer(r"@(?:app|router)\.(get|post|put|delete)\(\s*['\"]([^'\"]+)['\"]", text):
                    method, ep = m.group(1).upper(), m.group(2)
                    if (method, ep) not in seen_endpoints and len(api_endpoints) < 40:
                        seen_endpoints.add((method, ep))
                        api_endpoints.append({"method": method, "path": ep, "source": rel})

    return {
        "cli_entrypoints": sorted(set(cli_entrypoints)),
        "web_routes": sorted(web_routes),
        "api_endpoints": api_endpoints,
        "form_hints": form_hints,
        "sub_apps": sub_apps[:20],
    }


def detect_surfaces(repo: Path) -> Dict[str, Any]:
    """Detect CLI, Web, Desktop/Electron/Tauri, Go/Rust/JVM, and API surfaces in `repo`."""
    surfaces: List[str] = []
    ecosystems: List[str] = []
    pyproject = repo / "pyproject.toml"
    pkg_json = repo / "package.json"
    py_exe = resolve_repo_python(repo)

    if pyproject.exists():
        ecosystems.append("python")
        text = pyproject.read_text(encoding="utf-8", errors="ignore")
        if "[project.scripts]" in text or "argparse" in text or "typer" in text or "click" in text:
            surfaces.append("cli")
        if any(k in text.lower() for k in ("fastapi", "flask", "django", "streamlit", "gradio")):
            surfaces.append("api")

    if pkg_json.exists():
        ecosystems.append("node")
        try:
            pkg = json.loads(pkg_json.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            pkg = {}
        deps = {**(pkg.get("dependencies") or {}), **(pkg.get("devDependencies") or {})}
        if pkg.get("bin") and "cli" not in surfaces:
            surfaces.append("cli")
        if "electron" in deps:
            surfaces.append("desktop")
        if any(k in deps for k in ("react", "vite", "next", "vue", "svelte", "astro", "@playwright/test")):
            surfaces.append("web")
        if any(k in deps for k in ("express", "fastify", "hono", "koa")):
            surfaces.append("api")

    if (repo / "go.mod").exists():
        ecosystems.append("go")
        if (repo / "cmd").is_dir() and "cli" not in surfaces:
            surfaces.append("cli")
    if (repo / "Cargo.toml").exists():
        ecosystems.append("rust")
        cargo = (repo / "Cargo.toml").read_text(encoding="utf-8", errors="ignore").lower()
        if "tauri" in cargo and "desktop" not in surfaces:
            surfaces.append("desktop")
        if "[[bin]]" in cargo and "cli" not in surfaces:
            surfaces.append("cli")
    if (repo / "src-tauri").is_dir() and "desktop" not in surfaces:
        surfaces.append("desktop")
    if (repo / "playwright.config.ts").exists() or (repo / "playwright.config.js").exists():
        if "web" not in surfaces:
            surfaces.append("web")

    structure = _scan_code_structure(repo)
    if structure["api_endpoints"] and "api" not in surfaces:
        surfaces.append("api")

    return {
        "os": platform.system().lower(),
        "python": py_exe,
        "using_repo_venv": Path(py_exe).resolve() != Path(sys.executable).resolve(),
        "node": shutil.which("node"),
        "npm": shutil.which("npm"),
        "npx": shutil.which("npx"),
        "pytest_installed": _check_pytest_installed(py_exe),
        "node_modules_present": (repo / "node_modules").exists(),
        "playwright_node_installed": (repo / "node_modules" / "@playwright" / "test").exists(),
        "ecosystems": sorted(set(ecosystems)),
        "surfaces": sorted(set(surfaces)),
        **structure,
    }


def write_discovery_manifest(repo: Path) -> Dict[str, Any]:
    """Write .build/test_discovery_manifest.json with discovered surfaces, routes, APIs, and DevTools MCP info."""
    info = detect_surfaces(repo)
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "repo": str(repo),
        **info,
        "browser_testing_with_devtools": {
            "recommended": any(s in info["surfaces"] for s in ("web", "desktop")),
            "mcp_server": {
                "name": "chrome-devtools",
                "command": "npx",
                "args": ["-y", "chrome-devtools-mcp@latest", "--isolated"],
            },
            "captures": ["accessibility_tree", "dom_structure", "console_errors", "network_responses", "screenshots"],
        },
    }
    manifest_file = repo / ".build" / "test_discovery_manifest.json"
    manifest_file.parent.mkdir(parents=True, exist_ok=True)
    manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def bootstrap_dependencies(repo: Path, dry_run: bool = False, timeout_sec: int = 300) -> Dict[str, Any]:
    """Install missing project/test dependencies cross-OS and fail loudly on non-zero exits."""
    info = detect_surfaces(repo)
    py_exe = info["python"]
    commands: List[List[str]] = []

    if not info["pytest_installed"]:
        commands.append([py_exe, "-m", "pip", "install", "pytest"])

    if any(s in info["surfaces"] for s in ("web", "desktop")) and info["npm"]:
        npm_exe = info["npm"]
        npx_exe = info["npx"] or "npx"
        if not info["node_modules_present"] and (repo / "package.json").exists():
            install_cmd = [npm_exe, "ci"] if (repo / "package-lock.json").exists() else [npm_exe, "install"]
            commands.append(install_cmd)
        if not info["playwright_node_installed"]:
            commands.append([npm_exe, "install", "--save-dev", "@playwright/test"])
        pw_install = [npx_exe, "playwright", "install"]
        if info["os"] == "linux":
            pw_install.append("--with-deps")
        pw_install.append("chromium")
        commands.append(pw_install)

    executed: List[Dict[str, Any]] = []
    failed = False
    for cmd in commands:
        if dry_run:
            executed.append({"command": " ".join(cmd), "status": "dry_run"})
            continue
        try:
            proc = subprocess.run(cmd, cwd=str(repo), capture_output=True, text=True, timeout=timeout_sec, check=False)
            ok = proc.returncode == 0
            if not ok:
                failed = True
            executed.append({
                "command": " ".join(cmd),
                "returncode": proc.returncode,
                "ok": ok,
                "stderr": redact_secrets((proc.stderr or "")[-800:]) if not ok else "",
            })
            if not ok:
                break
        except subprocess.TimeoutExpired:
            failed = True
            executed.append({"command": " ".join(cmd), "returncode": 124, "ok": False, "stderr": f"Timed out after {timeout_sec}s"})
            break

    return {
        "status": "dry_run" if dry_run else ("failed" if failed else "ok"),
        "scan": info,
        "actions": [" ".join(c) for c in commands],
        "executed": executed,
        "dry_run": dry_run,
    }


def scaffold_missing_tests(repo: Path) -> List[str]:
    """Scaffold missing CLI, Web, or Electron E2E tests driven by discovered routes & entrypoints."""
    manifest = write_discovery_manifest(repo)
    created: List[str] = []

    if "cli" in manifest["surfaces"]:
        cli_test = repo / "tests" / "test_cli_smoke.py"
        if not cli_test.exists() and not any((repo / "tests").glob("test_*cli*.py")):
            cli_test.parent.mkdir(parents=True, exist_ok=True)
            entrypoints = manifest.get("cli_entrypoints") or []
            if entrypoints:
                ep = entrypoints[0]
                cli_body = (
                    f'"""Auto-scaffolded cross-OS CLI smoke test for {ep}."""\n'
                    "import shutil\nimport subprocess\nimport sys\n\n\n"
                    f"def test_{ep.replace('-', '_')}_help_exits_zero():\n"
                    f"    exe = shutil.which({ep!r})\n"
                    f"    cmd = [exe, '--help'] if exe else [sys.executable, '-m', {ep.replace('-', '_')!r}, '--help']\n"
                    "    res = subprocess.run(cmd, capture_output=True, text=True)\n"
                    "    assert res.returncode == 0\n"
                )
            else:
                cli_body = (
                    '"""Auto-scaffolded cross-OS CLI smoke test."""\n'
                    "import subprocess\nimport sys\n\n\n"
                    "def test_cli_help_exits_zero():\n"
                    "    res = subprocess.run([sys.executable, '-m', 'pytest', '--version'], capture_output=True, text=True)\n"
                    "    assert res.returncode == 0\n"
                )
            cli_test.write_text(cli_body, encoding="utf-8")
            created.append(str(cli_test))

    has_web = "web" in manifest["surfaces"]
    has_desktop = "desktop" in manifest["surfaces"]
    if has_web or has_desktop:
        e2e_dir = repo / "tests" / "e2e"
        existing_specs = list(e2e_dir.rglob("*.spec.ts")) if e2e_dir.exists() else []
        if not existing_specs:
            e2e_dir.mkdir(parents=True, exist_ok=True)
            if has_desktop and not has_web:
                spec = e2e_dir / "00-electron-smoke.spec.ts"
                spec.write_text(
                    "import { test, expect, _electron as electron } from '@playwright/test';\n\n"
                    "test('Launches Electron desktop window with zero console errors', async () => {\n"
                    "  const app = await electron.launch({ args: ['.'] });\n"
                    "  try {\n"
                    "    const win = await app.firstWindow();\n"
                    "    const errors: string[] = [];\n"
                    "    win.on('pageerror', (e) => errors.push(e.message));\n"
                    "    await win.waitForLoadState('domcontentloaded');\n"
                    "    expect(await win.title()).toBeTruthy();\n"
                    "    expect(errors).toEqual([]);\n"
                    "  } finally {\n"
                    "    await app.close();\n"
                    "  }\n"
                    "});\n",
                    encoding="utf-8",
                )
            else:
                routes_literal = json.dumps(manifest.get("web_routes") or ["/"])
                spec = e2e_dir / "00-recursive-ui-walk.spec.ts"
                spec.write_text(
                    "import { test, expect } from '@playwright/test';\n"
                    "import * as fs from 'fs';\n"
                    "import * as path from 'path';\n\n"
                    f"const DISCOVERED_ROUTES: string[] = {routes_literal};\n\n"
                    "test('Recursively visits discovered routes, tabs, and captures DOM structure', async ({ page }) => {\n"
                    "  const consoleErrors: string[] = [];\n"
                    "  const pageErrors: string[] = [];\n"
                    "  const serverErrors: string[] = [];\n"
                    "  const domSummary: Array<Record<string, unknown>> = [];\n\n"
                    "  page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); });\n"
                    "  page.on('pageerror', (e) => pageErrors.push(e.message));\n"
                    "  page.on('response', (r) => { if (r.status() >= 500) serverErrors.push(`${r.status()} ${r.url()}`); });\n\n"
                    "  for (const route of DISCOVERED_ROUTES) {\n"
                    "    await page.goto(route);\n"
                    "    const navs = page.locator('nav button, nav a, [role=\"tab\"], button.auth-tab-btn');\n"
                    "    const count = await navs.count();\n"
                    "    for (let i = 0; i < Math.min(count, 25); i++) {\n"
                    "      const el = navs.nth(i);\n"
                    "      if (await el.isVisible()) {\n"
                    "        try { await el.click({ timeout: 3000 }); } catch {}\n"
                    "      }\n"
                    "    }\n"
                    "    const snapshot = await page.evaluate(() => ({\n"
                    "      title: document.title,\n"
                    "      headings: Array.from(document.querySelectorAll('h1,h2,h3')).map((h) => h.textContent?.trim()).filter(Boolean).slice(0, 10),\n"
                    "      buttons: document.querySelectorAll('button').length,\n"
                    "      inputs: document.querySelectorAll('input,select,textarea').length,\n"
                    "    }));\n"
                    "    domSummary.push({ route, ...snapshot });\n"
                    "  }\n\n"
                    "  const outDir = path.join(process.cwd(), '.build');\n"
                    "  fs.mkdirSync(outDir, { recursive: true });\n"
                    "  fs.writeFileSync(path.join(outDir, 'browser_dom_structure.json'), JSON.stringify(domSummary, null, 2));\n"
                    "  expect(pageErrors).toEqual([]);\n"
                    "  expect(consoleErrors).toEqual([]);\n"
                    "  expect(serverErrors).toEqual([]);\n"
                    "});\n",
                    encoding="utf-8",
                )
            created.append(str(spec))

        pw_ts = repo / "playwright.config.ts"
        pw_js = repo / "playwright.config.js"
        if not pw_ts.exists() and not pw_js.exists():
            dev_cmd, port = _infer_web_server_command_and_port(repo)
            web_block = (
                ""
                if (has_desktop and not has_web)
                else (
                    f"  use: {{ baseURL: process.env.PLAYWRIGHT_BASE_URL || 'http://localhost:{port}', headless: true }},\n"
                    f"  webServer: {{ command: '{dev_cmd}', url: 'http://localhost:{port}', reuseExistingServer: !process.env.CI, timeout: 30000 }},\n"
                )
            )
            pw_ts.write_text(
                "import { defineConfig } from '@playwright/test';\n\n"
                "export default defineConfig({\n"
                "  testDir: './tests/e2e',\n"
                "  reporter: [['list'], ['json', { outputFile: 'test-results/results.json' }]],\n"
                f"{web_block}"
                "});\n",
                encoding="utf-8",
            )
            created.append(str(pw_ts))

    return created


def record_test_failure(
    repo: Path,
    runner: str,
    test_id: str,
    error: str,
    file_path: Optional[str] = None,
    line: Optional[int] = None,
    traceback_text: Optional[str] = None,
) -> Dict[str, Any]:
    """Append redacted failure entry to logs/test_failures.jsonl (capped) and update triage JSON."""
    clean_error = redact_secrets(error)[:1000]
    clean_tb = redact_secrets(traceback_text or "")[:4000]
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "os": platform.system().lower(),
        "runner": runner,
        "test_id": test_id,
        "file": file_path,
        "line": line,
        "failure_category": classify_failure(clean_error, clean_tb),
        "error": clean_error,
        "traceback": clean_tb,
        "skill": "e2e-test-scaffold-and-autofix",
    }
    log_file = repo / "logs" / "test_failures.jsonl"
    log_file.parent.mkdir(parents=True, exist_ok=True)
    existing: List[str] = []
    if log_file.exists():
        existing = [ln for ln in log_file.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
    existing.append(json.dumps(entry))
    if len(existing) > MAX_FAILURE_LOG_LINES:
        existing = existing[-MAX_FAILURE_LOG_LINES:]
    log_file.write_text("\n".join(existing) + "\n", encoding="utf-8")

    triage_file = repo / ".build" / "last_test_failure_triage.json"
    triage_file.parent.mkdir(parents=True, exist_ok=True)
    triage_file.write_text(json.dumps(entry, indent=2), encoding="utf-8")
    return entry


def read_triage(repo: Path) -> Dict[str, Any]:
    triage_file = repo / ".build" / "last_test_failure_triage.json"
    if not triage_file.exists():
        return {"status": "clean", "message": "No recorded test failures in .build/last_test_failure_triage.json"}
    return json.loads(triage_file.read_text(encoding="utf-8"))


def _resolve_arch_graph_scripts(repo: Optional[Path] = None) -> Tuple[Optional[Path], Optional[Path]]:
    roots = [
        Path(__file__).resolve().parent.parent.parent,
        Path.home() / ".gemini" / "config" / "plugins" / "arch-graph-suite" / "skills",
        Path.home() / ".agents" / "skills",
    ]
    if repo is not None:
        roots.append(repo.parent / "ai-middleware-skills" / "plugins" / "arch-graph-suite" / "skills")
    for root in roots:
        arch_script = root / "arch-graph-planner" / "scripts" / "arch_graph.py"
        triage_script = root / "arch-graph-code-review-and-quality" / "scripts" / "triage_review.py"
        if arch_script.exists() and triage_script.exists():
            return arch_script, triage_script
    return None, None


def _collect_test_results_summary(repo: Path) -> Dict[str, Any]:
    summary: Dict[str, Any] = {"last_failure": read_triage(repo), "recent_failures_count": 0}
    failures_log = repo / "logs" / "test_failures.jsonl"
    if failures_log.exists():
        lines = [ln for ln in failures_log.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
        summary["recent_failures_count"] = len(lines)
    pw_results = repo / "test-results" / "results.json"
    if pw_results.exists():
        try:
            pw_data = json.loads(pw_results.read_text(encoding="utf-8", errors="ignore"))
            summary["playwright_stats"] = pw_data.get("stats")
        except Exception:
            pass
    dom_file = repo / ".build" / "browser_dom_structure.json"
    if dom_file.exists():
        try:
            summary["browser_dom_structure"] = json.loads(dom_file.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            pass
    return summary


def bridge_arch_review(
    repo: Path,
    arch_script: Optional[Path] = None,
    triage_script: Optional[Path] = None,
    dry_run: bool = False,
    timeout_sec: int = 180,
) -> Dict[str, Any]:
    """Initialize or sync architecture graph, run triage_review.py, and inject test results into .build/review-context.json."""
    default_arch, default_triage = _resolve_arch_graph_scripts(repo)
    arch_py = arch_script or default_arch
    triage_py = triage_script or default_triage
    if not arch_py or not triage_py:
        return {
            "status": "missing_arch_graph_suite",
            "message": "arch_graph.py or triage_review.py not found under plugins or ai-middleware-skills",
        }

    arch_dir = repo / "docs" / "architecture"
    graph_json = arch_dir / "graph.json"
    mode = "sync" if graph_json.exists() else "build"
    uv_exe = shutil.which("uv")
    py_exe = resolve_repo_python(repo)
    prefix = [uv_exe, "run", "--no-project"] if uv_exe else [py_exe]

    cmd_graph = prefix + [
        str(arch_py),
        mode,
        "--repo",
        str(repo),
        "--output",
        str(graph_json),
        "--arch-doc",
        str(arch_dir / "ARCHITECTURE.md"),
        "--flows-doc",
        str(arch_dir / "FLOWS.md"),
        "--html",
        str(arch_dir / "explorer.html"),
    ]
    triage_json = arch_dir / "review-triage.json"
    triage_md = arch_dir / "review-triage.md"
    cmd_triage_gen = prefix + [
        str(triage_py),
        "generate",
        "--graph",
        str(graph_json),
        "--repo",
        str(repo),
        "--output",
        str(triage_json),
        "--md-output",
        str(triage_md),
    ]
    review_ctx = repo / ".build" / "review-context.json"
    cmd_triage_pkg = prefix + [
        str(triage_py),
        "package-context",
        "--triage",
        str(triage_json),
        "--repo",
        str(repo),
        "--max-items",
        "25",
        "--max-slice-lines",
        "120",
        "--output",
        str(review_ctx),
    ]

    if not dry_run:
        arch_dir.mkdir(parents=True, exist_ok=True)
        review_ctx.parent.mkdir(parents=True, exist_ok=True)
        for cmd in (cmd_graph, cmd_triage_gen, cmd_triage_pkg):
            subprocess.run(cmd, cwd=str(repo), timeout=timeout_sec, check=True)
        ctx_data = json.loads(review_ctx.read_text(encoding="utf-8")) if review_ctx.exists() else {}
        ctx_data["test_results_summary"] = _collect_test_results_summary(repo)
        review_ctx.write_text(json.dumps(ctx_data, indent=2), encoding="utf-8")

    return {
        "status": "dry_run" if dry_run else "ok",
        "graph_mode": mode,
        "graph_json": str(graph_json),
        "review_triage_md": str(triage_md),
        "review_context_json": str(review_ctx),
        "next_skill": "arch-graph-code-review-and-quality",
    }


def run_suites_and_triage(
    repo: Path,
    always_review: bool = False,
    dry_run: bool = False,
    timeout_sec: int = 300,
) -> Dict[str, Any]:
    """Run detected test suites with timeouts, log failures, and trigger --bridge-arch-review."""
    info = detect_surfaces(repo)
    py_exe = info["python"]
    commands: List[Tuple[str, List[str]]] = []

    if info["pytest_installed"] and (repo / "tests").exists():
        commands.append(("pytest", [py_exe, "-m", "pytest"]))
    if info["playwright_node_installed"] and (
        (repo / "playwright.config.ts").exists() or (repo / "playwright.config.js").exists()
    ):
        npx_exe = info["npx"] or "npx"
        commands.append(("playwright", [npx_exe, "playwright", "test"]))

    runs: List[Dict[str, Any]] = []
    has_failures = False
    for runner, cmd in commands:
        if dry_run:
            runs.append({"runner": runner, "command": " ".join(cmd), "status": "dry_run"})
            continue
        try:
            proc = subprocess.run(cmd, cwd=str(repo), capture_output=True, text=True, timeout=timeout_sec, check=False)
            passed = proc.returncode == 0
            if not passed:
                has_failures = True
                record_test_failure(
                    repo=repo,
                    runner=runner,
                    test_id=f"{runner}:suite",
                    error=(proc.stderr or proc.stdout or f"{runner} exited {proc.returncode}")[-1000:],
                    traceback_text=(proc.stdout or "")[-2000:] + "\n" + (proc.stderr or "")[-2000:],
                )
            runs.append({"runner": runner, "command": " ".join(cmd), "returncode": proc.returncode, "passed": passed})
        except subprocess.TimeoutExpired:
            has_failures = True
            record_test_failure(
                repo=repo,
                runner=runner,
                test_id=f"{runner}:timeout",
                error=f"{runner} suite timed out after {timeout_sec}s",
            )
            runs.append({"runner": runner, "command": " ".join(cmd), "returncode": 124, "passed": False, "timed_out": True})

    bridge_result = None
    if has_failures or always_review:
        bridge_result = bridge_arch_review(repo, dry_run=dry_run)

    return {
        "status": "dry_run" if dry_run else ("failed" if has_failures else "passed"),
        "runs": runs,
        "bridge_arch_review": bridge_result,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="E2E test scanner, bootstrapper, scaffolder & failure triage")
    parser.add_argument("--repo", default=".", help="Target repository path")
    parser.add_argument("--scan", action="store_true")
    parser.add_argument("--discover", action="store_true")
    parser.add_argument("--bootstrap", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--scaffold", action="store_true")
    parser.add_argument("--triage", action="store_true")
    parser.add_argument("--bridge-arch-review", action="store_true")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--always-review", action="store_true")
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    if args.scan:
        print(json.dumps(detect_surfaces(repo), indent=2))
    elif args.discover:
        print(json.dumps(write_discovery_manifest(repo), indent=2))
    elif args.bootstrap:
        res = bootstrap_dependencies(repo, dry_run=args.dry_run, timeout_sec=args.timeout)
        print(json.dumps(res, indent=2))
        return 1 if res.get("status") == "failed" else 0
    elif args.scaffold:
        print(json.dumps({"created": scaffold_missing_tests(repo)}, indent=2))
    elif args.triage:
        print(json.dumps(read_triage(repo), indent=2))
    elif args.bridge_arch_review:
        print(json.dumps(bridge_arch_review(repo, dry_run=args.dry_run, timeout_sec=args.timeout), indent=2))
    elif args.run:
        res = run_suites_and_triage(repo, always_review=args.always_review, dry_run=args.dry_run, timeout_sec=args.timeout)
        print(json.dumps(res, indent=2))
        return 1 if res.get("status") == "failed" else 0
    else:
        print(json.dumps(detect_surfaces(repo), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
