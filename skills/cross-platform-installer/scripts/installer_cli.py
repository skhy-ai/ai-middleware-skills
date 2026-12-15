#!/usr/bin/env python3
"""Cross-platform installer inspection, matrix planning, scaffolding, and verification CLI.

Stdlib-only CLI intended to be invoked via `uv run scripts/installer_cli.py`.
Every subcommand writes structured JSON to `--output` and keeps stdout concise.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import tomllib  # Python 3.11+
except ImportError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]

SKILL_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = SKILL_ROOT / "templates"

SUPPORTED_OSES = ("windows", "macos", "linux")

ADAPTER_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "python": {
        "bundler": "pyinstaller",
        "windows_cmd": 'python -m venv .build/venv && .build\\venv\\Scripts\\pip install -e . pyinstaller && .build\\venv\\Scripts\\pyinstaller --onefile --name "{bin_name}" --distpath dist/cli --workpath .build/pyi "{entrypoint}"',
        "unix_cmd": 'python3 -m venv .build/venv && .build/venv/bin/pip install -e . pyinstaller && .build/venv/bin/pyinstaller --onefile --name "{bin_name}" --distpath dist/cli --workpath .build/pyi "{entrypoint}"',
        "windows_bin": "dist/cli/{bin_name}.exe",
        "unix_bin": "dist/cli/{bin_name}",
    },
    "node": {
        "bundler": "bun-or-pkg",
        "windows_cmd": 'npm ci && npm run build --if-present && npx --yes @yao-pkg/pkg . --targets node20-win-x64 --output "dist/cli/{bin_name}.exe"',
        "unix_cmd": 'npm ci && npm run build --if-present && npx --yes @yao-pkg/pkg . --targets host --output "dist/cli/{bin_name}"',
        "windows_bin": "dist/cli/{bin_name}.exe",
        "unix_bin": "dist/cli/{bin_name}",
    },
    "rust": {
        "bundler": "cargo",
        "windows_cmd": 'cargo build --release {feature_flags} && if not exist dist\\cli mkdir dist\\cli && copy /Y "target\\release\\{bin_name}.exe" "dist\\cli\\{bin_name}.exe"',
        "unix_cmd": 'cargo build --release {feature_flags} && mkdir -p dist/cli && cp "target/release/{bin_name}" "dist/cli/{bin_name}"',
        "windows_bin": "dist/cli/{bin_name}.exe",
        "unix_bin": "dist/cli/{bin_name}",
    },
    "go": {
        "bundler": "go-build",
        "windows_cmd": 'if not exist dist\\cli mkdir dist\\cli && go build {tag_flags} -o "dist/cli/{bin_name}.exe" {entrypoint}',
        "unix_cmd": 'mkdir -p dist/cli && go build {tag_flags} -o "dist/cli/{bin_name}" {entrypoint}',
        "windows_bin": "dist/cli/{bin_name}.exe",
        "unix_bin": "dist/cli/{bin_name}",
    },
    "cpp": {
        "bundler": "cmake",
        "windows_cmd": 'cmake -B .build/cmake -DCMAKE_BUILD_TYPE=Release && cmake --build .build/cmake --config Release && if not exist dist\\cli mkdir dist\\cli && copy /Y ".build\\cmake\\Release\\{bin_name}.exe" "dist\\cli\\{bin_name}.exe"',
        "unix_cmd": 'cmake -B .build/cmake -DCMAKE_BUILD_TYPE=Release && cmake --build .build/cmake && mkdir -p dist/cli && cp ".build/cmake/{bin_name}" "dist/cli/{bin_name}"',
        "windows_bin": "dist/cli/{bin_name}.exe",
        "unix_bin": "dist/cli/{bin_name}",
    },
    "dotnet": {
        "bundler": "dotnet-publish",
        "windows_cmd": 'dotnet publish -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -o dist/cli',
        "unix_cmd": 'dotnet publish -c Release --self-contained true -p:PublishSingleFile=true -o dist/cli',
        "windows_bin": "dist/cli/{bin_name}.exe",
        "unix_bin": "dist/cli/{bin_name}",
    },
    "custom": {
        "bundler": "custom",
        "windows_cmd": 'echo "Set custom build command in installer-matrix.json" && exit 1',
        "unix_cmd": 'echo "Set custom build command in installer-matrix.json" && exit 1',
        "windows_bin": "dist/cli/{bin_name}.exe",
        "unix_bin": "dist/cli/{bin_name}",
    },
}


def slugify(value: str) -> str:
    """Normalizes a project or binary name into a safe lowercase slug."""
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip().lower()).strip("-_")
    return cleaned or "app"


def write_json_output(output_path: Path, payload: Dict[str, Any]) -> None:
    """Writes indented JSON to disk, creating parent directories if needed."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _parse_toml_file(path: Path) -> Dict[str, Any]:
    """Parses a TOML file using stdlib tomllib when available."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if tomllib is not None:
        try:
            return tomllib.loads(text)
        except Exception:
            return {}
    return {}


def _detect_python(repo: Path) -> Optional[Dict[str, Any]]:
    pyproject = repo / "pyproject.toml"
    setup_py = repo / "setup.py"
    reqs = repo / "requirements.txt"
    if not any(p.exists() for p in (pyproject, setup_py, reqs)):
        return None

    name = repo.name
    version = "0.1.0"
    extras: List[str] = []
    entrypoint = ""

    if pyproject.exists():
        data = _parse_toml_file(pyproject)
        proj = data.get("project", {}) if isinstance(data, dict) else {}
        if isinstance(proj, dict):
            name = str(proj.get("name") or name)
            version = str(proj.get("version") or version)
            opt_deps = proj.get("optional-dependencies", {})
            if isinstance(opt_deps, dict):
                extras = sorted(str(k) for k in opt_deps.keys())
            scripts = proj.get("scripts", {})
            if isinstance(scripts, dict) and scripts:
                first_bin, first_target = next(iter(scripts.items()))
                name = str(first_bin)
                entrypoint = str(first_target).split(":")[0].replace(".", "/") + ".py"

    if not entrypoint:
        for candidate in (f"{slugify(name).replace('-', '_')}/cli.py", f"{slugify(name).replace('-', '_')}/__main__.py", "main.py", "app.py"):
            if (repo / candidate).exists():
                entrypoint = candidate
                break

    return {
        "language": "python",
        "manifest": "pyproject.toml" if pyproject.exists() else ("setup.py" if setup_py.exists() else "requirements.txt"),
        "app_name": name,
        "bin_name": slugify(name),
        "version": version,
        "entrypoint": entrypoint or "main.py",
        "extras": extras,
    }


def _detect_node(repo: Path) -> Optional[Dict[str, Any]]:
    pkg_json = repo / "package.json"
    if not pkg_json.exists():
        return None
    try:
        data = json.loads(pkg_json.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        data = {}

    raw_name = str(data.get("name") or repo.name).split("/")[-1]
    version = str(data.get("version") or "0.1.0")
    bin_field = data.get("bin")
    bin_name = raw_name
    entrypoint = str(data.get("main") or "index.js")
    if isinstance(bin_field, dict) and bin_field:
        bin_name, entrypoint = next(iter(bin_field.items()))
    elif isinstance(bin_field, str) and bin_field:
        entrypoint = bin_field

    opt_deps = data.get("optionalDependencies", {})
    extras = sorted(str(k) for k in opt_deps.keys()) if isinstance(opt_deps, dict) else []

    return {
        "language": "node",
        "manifest": "package.json",
        "app_name": raw_name,
        "bin_name": slugify(str(bin_name)),
        "version": version,
        "entrypoint": str(entrypoint),
        "extras": extras,
    }


def _detect_rust(repo: Path) -> Optional[Dict[str, Any]]:
    cargo = repo / "Cargo.toml"
    if not cargo.exists():
        return None
    data = _parse_toml_file(cargo)
    pkg = data.get("package", {}) if isinstance(data, dict) else {}
    name = str(pkg.get("name") or repo.name) if isinstance(pkg, dict) else repo.name
    version = str(pkg.get("version") or "0.1.0") if isinstance(pkg, dict) else "0.1.0"
    features = data.get("features", {}) if isinstance(data, dict) else {}
    extras = sorted(str(k) for k in features.keys() if k != "default") if isinstance(features, dict) else []
    bins = data.get("bin", []) if isinstance(data, dict) else []
    bin_name = str(bins[0].get("name")) if isinstance(bins, list) and bins and isinstance(bins[0], dict) and bins[0].get("name") else name
    return {
        "language": "rust",
        "manifest": "Cargo.toml",
        "app_name": name,
        "bin_name": slugify(bin_name),
        "version": version,
        "entrypoint": "src/main.rs",
        "extras": extras,
    }


def _detect_go(repo: Path) -> Optional[Dict[str, Any]]:
    gomod = repo / "go.mod"
    if not gomod.exists():
        return None
    text = gomod.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"^module\s+(\S+)", text, re.MULTILINE)
    mod_name = match.group(1).split("/")[-1] if match else repo.name
    entrypoint = "."
    cmd_dir = repo / "cmd"
    if cmd_dir.is_dir():
        subdirs = [d for d in cmd_dir.iterdir() if d.is_dir()]
        if len(subdirs) == 1:
            entrypoint = f"./cmd/{subdirs[0].name}"
            mod_name = subdirs[0].name
    return {
        "language": "go",
        "manifest": "go.mod",
        "app_name": mod_name,
        "bin_name": slugify(mod_name),
        "version": "0.1.0",
        "entrypoint": entrypoint,
        "extras": [],
    }


def _detect_cpp(repo: Path) -> Optional[Dict[str, Any]]:
    cmake = repo / "CMakeLists.txt"
    makefile = repo / "Makefile"
    if not cmake.exists() and not makefile.exists():
        return None
    name = repo.name
    if cmake.exists():
        text = cmake.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"project\s*\(\s*([A-Za-z0-9_.-]+)", text, re.IGNORECASE)
        if m:
            name = m.group(1)
    return {
        "language": "cpp",
        "manifest": "CMakeLists.txt" if cmake.exists() else "Makefile",
        "app_name": name,
        "bin_name": slugify(name),
        "version": "0.1.0",
        "entrypoint": "CMakeLists.txt" if cmake.exists() else "Makefile",
        "extras": [],
    }


def _detect_dotnet(repo: Path) -> Optional[Dict[str, Any]]:
    csprojs = sorted(repo.glob("*.csproj"))
    slns = sorted(repo.glob("*.sln"))
    if not csprojs and not slns:
        return None
    target = csprojs[0] if csprojs else slns[0]
    return {
        "language": "dotnet",
        "manifest": target.name,
        "app_name": target.stem,
        "bin_name": slugify(target.stem),
        "version": "0.1.0",
        "entrypoint": target.name,
        "extras": [],
    }


DETECTORS = (_detect_python, _detect_node, _detect_rust, _detect_go, _detect_cpp, _detect_dotnet)


def inspect_repo(repo: Path) -> Dict[str, Any]:
    """Inspects a repository root and direct subpackages for language ecosystems and extras."""
    if not repo.is_dir():
        raise FileNotFoundError(f"Repository path does not exist or is not a directory: {repo}")

    components: List[Dict[str, Any]] = []
    for detector in DETECTORS:
        found = detector(repo)
        if found:
            found["path"] = "."
            components.append(found)

    for sub_parent in ("packages", "apps", "services"):
        parent_dir = repo / sub_parent
        if parent_dir.is_dir():
            for child in sorted(parent_dir.iterdir()):
                if not child.is_dir() or child.name.startswith("."):
                    continue
                for detector in DETECTORS:
                    found = detector(child)
                    if found:
                        found["path"] = f"{sub_parent}/{child.name}"
                        components.append(found)

    if not components:
        components.append({
            "language": "custom",
            "manifest": "none",
            "path": ".",
            "app_name": repo.name,
            "bin_name": slugify(repo.name),
            "version": "0.1.0",
            "entrypoint": "",
            "extras": [],
        })

    primary = components[0]
    existing_workflows = sorted(
        str(p.relative_to(repo)).replace("\\", "/")
        for p in (repo / ".github" / "workflows").glob("*.y*ml")
    ) if (repo / ".github" / "workflows").is_dir() else []

    return {
        "repo": str(repo.resolve()),
        "primary_language": primary["language"],
        "is_polyglot": len({c["language"] for c in components}) > 1,
        "app_name": primary["app_name"],
        "bin_name": primary["bin_name"],
        "version": primary["version"],
        "components": components,
        "existing_workflows": existing_workflows,
    }


def _bundle_compatible_oses(bundle_name: str, explicit_oses: Optional[List[str]]) -> List[str]:
    """Determines compatible OSes for a dependency bundle based on config or well-known heuristics."""
    if explicit_oses:
        return [o for o in explicit_oses if o in SUPPORTED_OSES]
    lower = bundle_name.lower()
    if any(tok in lower for tok in ("mlx", "apple", "metal", "darwin", "macos")):
        return ["macos"]
    if any(tok in lower for tok in ("cuda", "vllm", "sglang", "tensorrt", "rocm")):
        return ["linux", "windows"] if "rocm" not in lower else ["linux"]
    if any(tok in lower for tok in ("win", "directml")):
        return ["windows"]
    return list(SUPPORTED_OSES)


def _format_build_command(
    language: str,
    target_os: str,
    bin_name: str,
    entrypoint: str,
    bundle: str,
    override_cmd: Optional[str],
) -> Tuple[str, str]:
    adapter = ADAPTER_DEFAULTS.get(language, ADAPTER_DEFAULTS["custom"])
    is_win = target_os == "windows"
    raw_bin = (adapter["windows_bin"] if is_win else adapter["unix_bin"]).format(bin_name=bin_name)

    if override_cmd:
        return override_cmd, raw_bin

    feature_flags = ""
    tag_flags = ""
    if bundle != "core":
        if language == "rust":
            feature_flags = f"--features {bundle}"
        elif language == "go":
            tag_flags = f"-tags {bundle}"

    template_cmd = adapter["windows_cmd"] if is_win else adapter["unix_cmd"]
    cmd = template_cmd.format(
        bin_name=bin_name,
        entrypoint=entrypoint or ".",
        feature_flags=feature_flags,
        tag_flags=tag_flags,
    ).strip()
    if language == "python" and bundle != "core":
        cmd = cmd.replace("pip install -e .", f'pip install -e ".[{bundle}]"')
    return cmd, raw_bin


def plan_matrix(
    inspect_data: Dict[str, Any],
    oses: List[str],
    config_data: Optional[Dict[str, Any]],
    skip_incompatible: bool,
) -> Dict[str, Any]:
    """Plans OS x dependency bundle targets and checks compatibility."""
    invalid_oses = [o for o in oses if o not in SUPPORTED_OSES]
    if invalid_oses:
        raise ValueError(f"Unsupported OS targets: {', '.join(invalid_oses)}. Expected any of: {', '.join(SUPPORTED_OSES)}")

    primary = inspect_data["components"][0]
    language = str((config_data or {}).get("language") or primary["language"])
    app_name = str((config_data or {}).get("app_name") or inspect_data["app_name"])
    bin_name = slugify(str((config_data or {}).get("bin_name") or inspect_data["bin_name"]))
    version = str((config_data or {}).get("version") or inspect_data["version"])
    entrypoint = str((config_data or {}).get("entrypoint") or primary.get("entrypoint") or "")
    smoke_args = str((config_data or {}).get("smoke_args") or "--help")

    raw_bundles: List[Dict[str, Any]] = []
    if config_data and isinstance(config_data.get("bundles"), list) and config_data["bundles"]:
        raw_bundles = config_data["bundles"]
    else:
        raw_bundles.append({"name": "core", "oses": list(SUPPORTED_OSES)})
        for extra in primary.get("extras", []):
            raw_bundles.append({"name": str(extra), "oses": None})

    targets: List[Dict[str, Any]] = []
    warnings: List[str] = []
    host_os = _host_os()
    runner_map = {"windows": "windows-latest", "macos": "macos-latest", "linux": "ubuntu-latest"}
    billable_multipliers = {"windows": 2, "macos": 10, "linux": 1}

    for bundle_cfg in raw_bundles:
        b_name = str(bundle_cfg.get("name") or "core")
        compat_oses = _bundle_compatible_oses(b_name, bundle_cfg.get("oses"))
        system_deps = bundle_cfg.get("system_deps", {}) if isinstance(bundle_cfg.get("system_deps"), dict) else {}
        build_cmds = bundle_cfg.get("build_commands", {}) if isinstance(bundle_cfg.get("build_commands"), dict) else {}

        for target_os in oses:
            if target_os not in compat_oses:
                msg = f"Bundle '{b_name}' is incompatible with OS '{target_os}' (supported: {', '.join(compat_oses)})."
                if not skip_incompatible:
                    raise RuntimeError(f"{msg} Re-run with --skip-incompatible to skip incompatible targets.")
                warnings.append(f"SKIPPED: {msg}")
                continue

            cmd, built_bin = _format_build_command(
                language=language,
                target_os=target_os,
                bin_name=bin_name,
                entrypoint=entrypoint,
                bundle=b_name,
                override_cmd=build_cmds.get(target_os),
            )
            packager = {"windows": "nsis", "macos": "pkgbuild", "linux": "dpkg-deb"}[target_os]
            targets.append({
                "os": target_os,
                "bundle": b_name,
                "language": language,
                "packager": packager,
                "runner": runner_map[target_os],
                "billable_multiplier": billable_multipliers[target_os],
                "build_location": "local" if target_os == host_os else "ci-runner",
                "fallback_archive": "zip" if target_os == "windows" else "tar.gz",
                "system_deps": system_deps.get(target_os, []),
                "build_command": cmd,
                "built_binary": built_bin,
            })

    ci_cost_notes = [
        f"Target OS '{target_os}' is foreign to this {host_os} host: native bundlers "
        f"(e.g. PyInstaller) cannot cross-compile for it locally. Build on a native "
        f"machine or the {runner_map[target_os]} CI runner "
        f"({billable_multipliers[target_os]}x billable minutes); dispatch it "
        f"separately (os={target_os}) instead of a full-matrix run."
        for target_os in sorted({t["os"] for t in targets})
        if target_os != host_os
    ]

    return {
        "repo": inspect_data["repo"],
        "host_os": host_os,
        "ci_cost_notes": ci_cost_notes,
        "app_name": app_name,
        "app_slug": slugify(app_name),
        "bin_name": bin_name,
        "version": version,
        "language": language,
        "smoke_args": smoke_args,
        "requested_oses": oses,
        "targets": targets,
        "warnings": warnings,
    }


def _host_os() -> str:
    sys_name = platform.system().lower()
    return "windows" if sys_name == "windows" else ("macos" if sys_name == "darwin" else "linux")


def check_packagers() -> Dict[str, Any]:
    """Checks native packagers on the current host OS and surfaces policy guidance.

    Reports every OS packager's presence on this host plus which OSes can be
    built locally (native compile host + packager both required). The legacy
    host-relative ``tools`` / ``missing`` / ``all_ready`` fields keep their
    historical semantics for backward compatibility; ``all_ready`` therefore
    only means "this host OS is ready", NOT that every target OS is buildable
    locally.
    """
    host_os = _host_os()

    nsis_path = shutil.which("makensis") or (
        r"C:\Program Files (x86)\NSIS\makensis.exe"
        if Path(r"C:\Program Files (x86)\NSIS\makensis.exe").exists()
        else None
    )
    packagers_by_os = {
        "windows": {"tool": "makensis", "present": bool(nsis_path)},
        "macos": {"tool": "pkgbuild", "present": bool(shutil.which("pkgbuild"))},
        "linux": {"tool": "dpkg-deb", "present": bool(shutil.which("dpkg-deb"))},
    }
    local_buildable = {
        target_os: (host_os == target_os and info["present"])
        for target_os, info in packagers_by_os.items()
    }

    tools: Dict[str, bool] = {}
    if host_os == "windows":
        tools["makensis"] = bool(nsis_path)
    elif host_os == "macos":
        tools["pkgbuild"] = packagers_by_os["macos"]["present"]
    else:
        tools["dpkg-deb"] = packagers_by_os["linux"]["present"]
        tools["tar"] = bool(shutil.which("tar"))

    missing = [name for name, present in tools.items() if not present]
    notes = [
        f"OS '{target_os}' cannot be built locally on this {host_os} host "
        f"(native compile + {info['tool']} required); build it on a native machine "
        f"or a CI runner (budget the runner's billable-minute multiplier)."
        for target_os, info in packagers_by_os.items()
        if not local_buildable[target_os]
    ]
    policy_notice = (
        "Native packagers (NSIS, pkgbuild, dpkg-deb) can configure OS firewall rules, "
        "PATH/registry entries, and uninstallers, whereas plain .zip/.tar.gz archives cannot. "
        "Prompt the user before downloading missing packagers or falling back to an archive."
    )
    return {
        "host_os": host_os,
        "tools": tools,
        "packagers_by_os": packagers_by_os,
        "local_buildable": local_buildable,
        "notes": notes,
        "missing": missing,
        "all_ready": len(missing) == 0,
        "policy_notice": policy_notice,
    }


def _render_template(template_rel: str, replacements: Dict[str, str]) -> str:
    content = (TEMPLATES_DIR / template_rel).read_text(encoding="utf-8")
    for key, val in replacements.items():
        content = content.replace(key, val)
    return content


def _build_ci_jobs_yaml(matrix: Dict[str, Any]) -> Tuple[str, str]:
    """Generates GitHub Actions job YAML blocks per OS from matrix targets."""
    by_os: Dict[str, List[Dict[str, Any]]] = {}
    for target in matrix.get("targets", []):
        by_os.setdefault(target["os"], []).append(target)

    runner_map = {
        "windows": "windows-latest",
        "macos": "macos-latest",
        "linux": "ubuntu-latest",
    }
    timeout_map = {"windows": 45, "macos": 30, "linux": 60}
    job_blocks: List[str] = []
    job_ids: List[str] = []

    for target_os, targets in by_os.items():
        job_id = f"build-{target_os}"
        job_ids.append(job_id)
        bundles = ", ".join(dict.fromkeys(t["bundle"] for t in targets))
        runner = runner_map[target_os]
        if target_os == "windows":
            step_cmd = (
                "          if (-not (Get-Command makensis -ErrorAction SilentlyContinue)) {\n"
                "            if (Get-Command choco -ErrorAction SilentlyContinue) { choco install nsis -y }\n"
                "          }\n"
                "          pwsh -File scripts/installers/windows/build_windows.ps1 -Bundle \"${{ matrix.bundle }}\" -Version \"$VER\" -InstallPackager"
            )
            shell_line = "        shell: pwsh\n"
            artifact_path = "dist/installers/windows/**/*"
        elif target_os == "macos":
            step_cmd = "          bash scripts/installers/macos/build_macos.sh \"${{ matrix.bundle }}\" \"$VER\""
            shell_line = ""
            artifact_path = "dist/installers/macos/**/*"
        else:
            step_cmd = (
                "          sudo apt-get update && sudo apt-get install -y dpkg\n"
                "          bash scripts/installers/linux/build_linux.sh \"${{ matrix.bundle }}\" \"$VER\""
            )
            shell_line = ""
            artifact_path = "dist/installers/linux/**/*"

        os_if = (
            "    if: ${{ (github.event_name != 'workflow_dispatch' || inputs.os == 'all' "
            "|| inputs.os == '" + target_os + "') && (github.event_name != 'workflow_dispatch' "
            "|| inputs.bundle == 'all' || inputs.bundle == matrix.bundle) }}\n"
        )
        block = (
            f"  {job_id}:\n"
            + os_if
            + f"    timeout-minutes: {timeout_map[target_os]}\n"
            f"    runs-on: {runner}\n"
            f"    strategy:\n"
            f"      fail-fast: false\n"
            f"      matrix:\n"
            f"        bundle: [{bundles}]\n"
            f"    steps:\n"
            f"      - uses: actions/checkout@v4\n"
            f"      - name: Build {target_os} installer\n"
            f"{shell_line}"
            f"        run: |\n"
            f"          VER=\"${{{{ github.event.inputs.release_tag || github.ref_name || '{matrix['version']}' }}}}\"\n"
            f"          VER=\"${{VER#v}}\"\n"
            f"{step_cmd}\n"
            f"      - uses: actions/upload-artifact@v4\n"
            f"        with:\n"
            f"          name: {target_os}-${{{{ matrix.bundle }}}}\n"
            f"          path: {artifact_path}\n"
            f"          retention-days: 7\n"
            f"          if-no-files-found: error\n"
        )
        job_blocks.append(block)

    needs_guard = " && ".join(
        f"(needs.{jid}.result == 'success' || needs.{jid}.result == 'skipped')"
        for jid in job_ids
    )
    publish_if = (
        "always() && !cancelled() && (" + needs_guard + ") && "
        "(startsWith(github.ref, 'refs/tags/v') || github.event_name == 'workflow_dispatch')"
    )
    return "\n".join(job_blocks), ", ".join(job_ids), publish_if


def scaffold_installers(
    matrix: Dict[str, Any],
    repo: Path,
    target_dir: Path,
    include_ci: bool,
    force: bool,
    network_policy: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Renders OS installer scripts and optional CI workflow into target_dir."""
    created: List[str] = []
    skipped: List[str] = []

    rel_root = os.path.relpath(repo.resolve(), (target_dir / "windows").resolve()).replace("\\", "/")
    rel_root_posix = os.path.relpath(repo.resolve(), (target_dir / "macos").resolve()).replace("\\", "/")

    targets_by_os: Dict[str, Dict[str, Any]] = {}
    for t in matrix.get("targets", []):
        targets_by_os.setdefault(t["os"], t)

    inbound_ports = [str(p) for p in (network_policy or {}).get("inbound_ports", [])]
    ports_csv = ",".join(inbound_ports) if inbound_ports else "none"
    outbound_hosts = [
        f"{item['host']}:{item.get('port', 443)}"
        for item in (network_policy or {}).get("outbound_allowlist", [])
    ]
    hosts_csv = ",".join(outbound_hosts[:20]) if outbound_hosts else "none"
    has_service = bool((network_policy or {}).get("services_detected") or inbound_ports)

    first_bundle = matrix["targets"][0]["bundle"] if matrix.get("targets") else "core"
    common_vars = {
        "__APP_DISPLAY_NAME__": matrix["app_name"],
        "__APP_SLUG__": matrix["app_slug"],
        "__BIN_NAME__": matrix["bin_name"],
        "__DEFAULT_BUNDLE__": first_bundle,
        "__DEFAULT_VERSION__": matrix["version"],
        "__BUNDLE__": first_bundle,
        "__VERSION__": matrix["version"],
        "__SMOKE_ARGS__": matrix.get("smoke_args", "--help"),
        "__SOURCE_PATH__": f"dist\\cli\\{matrix['bin_name']}.exe",
        "__OUT_FILE__": f"dist\\installers\\windows\\{matrix['app_slug']}-{first_bundle}-windows-x64-{matrix['version']}-setup.exe",
        "__NSIS_COPY_FILES__": '  File "${SOURCE_PATH}"',
        "__INBOUND_PORTS_CSV__": ports_csv,
        "__OUTBOUND_HOSTS_CSV__": hosts_csv,
        "__HAS_SERVICE__": "1" if has_service else "0",
    }

    def write_out(path: Path, text: str) -> None:
        if path.exists() and not force:
            skipped.append(str(path))
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        created.append(str(path))

    if "windows" in targets_by_os:
        w = targets_by_os["windows"]
        w_vars = {
            **common_vars,
            "__REL_ROOT__": rel_root.replace("/", "\\"),
            "__WINDOWS_BUILD_CMD__": w["build_command"],
            "__WINDOWS_BUILT_BIN__": w["built_binary"].replace("/", "\\"),
        }
        write_out(target_dir / "windows" / "wizard.nsi", _render_template("windows/wizard.nsi.tmpl", w_vars))
        write_out(target_dir / "windows" / "install.ps1", _render_template("windows/install.ps1.tmpl", w_vars))
        write_out(target_dir / "windows" / "build_windows.ps1", _render_template("windows/build_windows.ps1.tmpl", w_vars))

    if "macos" in targets_by_os:
        m = targets_by_os["macos"]
        m_vars = {
            **common_vars,
            "__REL_ROOT__": rel_root_posix,
            "__MACOS_BUILD_CMD__": m["build_command"],
            "__MACOS_BUILT_BIN__": m["built_binary"],
        }
        write_out(target_dir / "macos" / "build_macos.sh", _render_template("macos/build_pkg.sh.tmpl", m_vars))
        write_out(target_dir / "macos" / "install.sh", _render_template("macos/install.sh.tmpl", m_vars))

    if "linux" in targets_by_os:
        l_target = targets_by_os["linux"]
        l_vars = {
            **common_vars,
            "__REL_ROOT__": rel_root_posix,
            "__LINUX_BUILD_CMD__": l_target["build_command"],
            "__LINUX_BUILT_BIN__": l_target["built_binary"],
        }
        write_out(target_dir / "linux" / "build_linux.sh", _render_template("linux/build_deb_tar.sh.tmpl", l_vars))
        write_out(target_dir / "linux" / "install.sh", _render_template("linux/install.sh.tmpl", l_vars))

    if include_ci and targets_by_os:
        jobs_yaml, job_ids, publish_if = _build_ci_jobs_yaml(matrix)
        ci_text = _render_template(
            "release-installers.yml.tmpl",
            {"__CI_JOBS__": jobs_yaml, "__CI_JOB_IDS__": job_ids, "__CI_PUBLISH_IF__": publish_if},
        )
        write_out(repo / ".github" / "workflows" / "release-installers.yml", ci_text)

    return {
        "repo": str(repo.resolve()),
        "target_dir": str(target_dir.resolve()),
        "created": created,
        "skipped": skipped,
    }


# ---------------------------------------------------------------------------
# Network, Service & SBOM Discovery
# ---------------------------------------------------------------------------

SCAN_SKIP_DIRS = {
    ".git", ".venv", "venv", "node_modules", ".build", "dist", "__pycache__",
    "target", "test-results", "playwright-report", "logs", "hf_cache", ".pytest_cache",
}

SCAN_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".rs", ".go",
    ".cs", ".cpp", ".cc", ".c", ".h", ".hpp", ".yml", ".yaml", ".toml",
    ".json", ".service", ".plist", ".env",
}

IGNORED_HOSTS = {
    "localhost", "127.0.0.1", "0.0.0.0", "example.com", "example.org", "example.net",
    "schemas.microsoft.com", "www.w3.org", "json-schema.org", "purl.org", "spdx.org",
}

UPDATE_DOWNLOAD_HOSTS = (
    "github.com", "githubusercontent.com", "pypi.org", "pythonhosted.org",
    "npmjs.org", "huggingface.co", "crates.io", "golang.org", "amazonaws.com",
    "cloudflarestorage.com", "jsdelivr.net", "unpkg.com", "docker.io",
)

PORT_PATTERNS = (
    re.compile(r"(?:EXPOSE|PORT|DEFAULT_PORT|SERVER_PORT)\s*[:=\s]\s*(\d{2,5})\b"),
    re.compile(r"\bport\s*[:=]\s*(\d{2,5})\b", re.IGNORECASE),
    re.compile(r"\.listen\(\s*(\d{2,5})\b"),
    re.compile(r"ListenAndServe\(\s*[\"']:(\d{2,5})[\"']"),
    re.compile(r"TcpListener::bind\(\s*[\"'][^\"']*:(\d{2,5})[\"']"),
)

URL_PATTERN = re.compile(r"(https?|wss?)://([A-Za-z0-9.-]+\.[A-Za-z]{2,})(?::(\d{2,5}))?")
SERVICE_HINT_PATTERN = re.compile(r"\b(uvicorn|FastAPI|express\(|http\.ListenAndServe|axum::|actix_web|systemd|launchd)\b")


def _categorize_host(host: str) -> str:
    lower = host.lower()
    if any(tok in lower for tok in UPDATE_DOWNLOAD_HOSTS):
        return "update-or-download"
    return "remote-api"


def scan_network(repo: Path) -> Dict[str, Any]:
    """Scans a repository for listening service ports and remote update/download/API hosts."""
    if not repo.is_dir():
        raise FileNotFoundError(f"Repository path does not exist or is not a directory: {repo}")

    ports_found: Dict[int, List[str]] = {}
    hosts_found: Dict[Tuple[str, int], List[str]] = {}
    service_hints: List[Dict[str, Any]] = []

    for root, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in SCAN_SKIP_DIRS and not d.startswith("."))
        for fname in sorted(files):
            fpath = Path(root) / fname
            if fpath.suffix.lower() not in SCAN_EXTENSIONS and not fname.startswith("Dockerfile") and fname != ".env.example":
                continue
            try:
                if fpath.stat().st_size > 512_000:
                    continue
                text = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            rel = str(fpath.relative_to(repo)).replace("\\", "/")

            for pat in PORT_PATTERNS:
                for m in pat.finditer(text):
                    port = int(m.group(1))
                    if 1 <= port <= 65535 and port not in (80, 443):
                        ports_found.setdefault(port, [])
                        if rel not in ports_found[port] and len(ports_found[port]) < 5:
                            ports_found[port].append(rel)

            for m in URL_PATTERN.finditer(text):
                scheme, host, explicit_port = m.group(1).lower(), m.group(2).lower(), m.group(3)
                if host in IGNORED_HOSTS or host.endswith(".local") or any(host.endswith(f".{ig}") for ig in IGNORED_HOSTS):
                    continue
                port = int(explicit_port) if explicit_port else (443 if scheme in ("https", "wss") else 80)
                key = (host, port)
                hosts_found.setdefault(key, [])
                if rel not in hosts_found[key] and len(hosts_found[key]) < 5:
                    hosts_found[key].append(rel)

            if SERVICE_HINT_PATTERN.search(text) or fname.endswith((".service", ".plist")):
                service_hints.append({"source_file": rel, "kind": "service-runtime"})

    inbound_ports = sorted(ports_found.keys())
    outbound_allowlist = [
        {
            "host": host,
            "port": port,
            "category": _categorize_host(host),
            "sources": sources,
        }
        for (host, port), sources in sorted(hosts_found.items())
    ]

    return {
        "repo": str(repo.resolve()),
        "default_mode": "restricted-allowlist",
        "supported_modes": ["restricted-allowlist", "air-gapped", "open"],
        "inbound_ports": inbound_ports,
        "port_sources": {str(p): srcs for p, srcs in sorted(ports_found.items())},
        "outbound_allowlist": outbound_allowlist,
        "services_detected": service_hints[:25],
        "review_required": True,
    }


def generate_sbom(repo: Path, matrix: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Generates a CycloneDX 1.5-compatible JSON SBOM from repo manifests and built artifacts."""
    if not repo.is_dir():
        raise FileNotFoundError(f"Repository path does not exist or is not a directory: {repo}")

    components: List[Dict[str, Any]] = []
    pyproject = repo / "pyproject.toml"
    if pyproject.exists():
        data = _parse_toml_file(pyproject)
        deps = data.get("project", {}).get("dependencies", []) if isinstance(data.get("project"), dict) else []
        for dep in deps:
            pkg = re.split(r"[<>=!~;\[\s]", str(dep), maxsplit=1)[0].strip()
            if pkg:
                components.append({"type": "library", "name": pkg, "ecosystem": "pypi"})

    pkg_json = repo / "package.json"
    if pkg_json.exists():
        try:
            pdata = json.loads(pkg_json.read_text(encoding="utf-8", errors="replace"))
            for name, ver in (pdata.get("dependencies") or {}).items():
                components.append({"type": "library", "name": str(name), "version": str(ver), "ecosystem": "npm"})
        except Exception:
            pass

    cargo = repo / "Cargo.toml"
    if cargo.exists():
        cdata = _parse_toml_file(cargo)
        deps = cdata.get("dependencies", {}) if isinstance(cdata, dict) else {}
        if isinstance(deps, dict):
            for name, spec in deps.items():
                ver = spec if isinstance(spec, str) else (spec.get("version", "") if isinstance(spec, dict) else "")
                components.append({"type": "library", "name": str(name), "version": str(ver), "ecosystem": "cargo"})

    artifacts: List[Dict[str, Any]] = []
    dist_dir = repo / "dist" / "installers"
    if dist_dir.is_dir():
        for file_path in sorted(dist_dir.rglob("*")):
            if file_path.is_file():
                artifacts.append({
                    "path": str(file_path.relative_to(repo)).replace("\\", "/"),
                    "sha256": _sha256_file(file_path),
                    "size_bytes": file_path.stat().st_size,
                })

    app_name = (matrix or {}).get("app_name") or repo.name
    version = (matrix or {}).get("version") or "0.1.0"
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {"type": "application", "name": app_name, "version": version},
            "tools": [{"name": "cross-platform-installer-cli"}],
        },
        "components": components,
        "built_artifacts": artifacts,
    }


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_artifact(artifact: Path, smoke_cmd: Optional[str], timeout: int) -> Tuple[Dict[str, Any], int]:
    """Computes artifact SHA-256 and runs an optional smoke command in an isolated temp directory."""
    if not artifact.is_file():
        raise FileNotFoundError(f"Artifact file not found: {artifact}")

    digest = _sha256_file(artifact)
    result: Dict[str, Any] = {
        "artifact": str(artifact.resolve()),
        "size_bytes": artifact.stat().st_size,
        "sha256": digest,
        "smoke_checked": False,
        "smoke_passed": None,
    }

    if not smoke_cmd:
        return result, 0

    with tempfile.TemporaryDirectory(prefix="installer_verify_") as tmp:
        tmp_path = Path(tmp)
        name_lower = artifact.name.lower()
        if name_lower.endswith(".zip"):
            with zipfile.ZipFile(artifact, "r") as zf:
                zf.extractall(tmp_path)
        elif name_lower.endswith(".tar.gz") or name_lower.endswith(".tgz"):
            with tarfile.open(artifact, "r:gz") as tf:
                tf.extractall(tmp_path)
        else:
            copied = tmp_path / artifact.name
            shutil.copy2(artifact, copied)
            if os.name != "nt":
                copied.chmod(0o755)

        args = shlex.split(smoke_cmd, posix=(os.name != "nt"))
        if os.name == "nt":
            args = [
                a[1:-1] if len(a) >= 2 and ((a[0] == '"' and a[-1] == '"') or (a[0] == "'" and a[-1] == "'")) else a
                for a in args
            ]
        if args and not Path(args[0]).is_absolute():
            candidate = tmp_path / args[0]
            if candidate.exists():
                args[0] = str(candidate)
            else:
                matches = list(tmp_path.rglob(args[0]))
                if matches:
                    args[0] = str(matches[0])

        proc = subprocess.run(
            args,
            cwd=str(tmp_path),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        result["smoke_checked"] = True
        result["smoke_command"] = args
        result["exit_code"] = proc.returncode
        result["stdout_tail"] = proc.stdout[-1000:]
        result["stderr_tail"] = proc.stderr[-1000:]
        result["smoke_passed"] = proc.returncode == 0
        return result, (0 if proc.returncode == 0 else 1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="installer_cli",
        description="Cross-platform installer inspection, matrix planning, scaffolding, and verification CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_inspect = sub.add_parser("inspect", help="Inspect a repository for languages, entrypoints, and extras.")
    p_inspect.add_argument("--repo", required=True, type=Path, help="Path to the target repository.")
    p_inspect.add_argument("--output", required=True, type=Path, help="Output JSON file path.")

    p_check = sub.add_parser("check-packagers", help="Check native packagers available on the current OS.")
    p_check.add_argument("--output", required=True, type=Path, help="Output JSON file path.")

    p_plan = sub.add_parser("plan-matrix", help="Plan OS x dependency bundle matrix.")
    p_plan.add_argument("--inspect", required=True, type=Path, help="Path to inspect.json.")
    p_plan.add_argument("--oses", required=True, help="Comma-separated OS list (windows,macos,linux).")
    p_plan.add_argument("--config", type=Path, default=None, help="Optional installer-matrix.json config.")
    p_plan.add_argument("--skip-incompatible", action="store_true", help="Skip OS-incompatible bundles with warnings.")
    p_plan.add_argument("--output", required=True, type=Path, help="Output JSON file path.")

    p_scaffold = sub.add_parser("scaffold", help="Generate OS installer scripts and optional CI workflow.")
    p_scaffold.add_argument("--matrix", required=True, type=Path, help="Path to matrix.json.")
    p_scaffold.add_argument("--repo", required=True, type=Path, help="Path to the target repository.")
    p_scaffold.add_argument("--target-dir", required=True, type=Path, help="Directory for generated OS scripts.")
    p_scaffold.add_argument("--network-policy", type=Path, default=None, help="Optional network-policy.json from scan-network.")
    p_scaffold.add_argument("--include-ci", action="store_true", help="Also generate .github/workflows/release-installers.yml.")
    p_scaffold.add_argument("--force", action="store_true", help="Overwrite existing generated files.")
    p_scaffold.add_argument("--output", required=True, type=Path, help="Output JSON file path.")

    p_scan = sub.add_parser("scan-network", help="Scan repo for services, listening ports, and remote update/API hosts.")
    p_scan.add_argument("--repo", required=True, type=Path, help="Path to the target repository.")
    p_scan.add_argument("--output", required=True, type=Path, help="Output network-policy.json path.")

    p_sbom = sub.add_parser("sbom", help="Generate CycloneDX-compatible SBOM and artifact checksums.")
    p_sbom.add_argument("--repo", required=True, type=Path, help="Path to the target repository.")
    p_sbom.add_argument("--matrix", type=Path, default=None, help="Optional matrix.json path.")
    p_sbom.add_argument("--output", required=True, type=Path, help="Output sbom.json path.")

    p_verify = sub.add_parser("verify", help="Verify an artifact checksum and optional smoke command outside repo.")
    p_verify.add_argument("--artifact", required=True, type=Path, help="Path to built executable or installer archive.")
    p_verify.add_argument("--smoke-cmd", default=None, help="Optional smoke command to run inside isolated temp dir.")
    p_verify.add_argument("--timeout", type=int, default=30, help="Smoke test timeout in seconds.")
    p_verify.add_argument("--output", required=True, type=Path, help="Output JSON file path.")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "inspect":
            payload = inspect_repo(args.repo)
            write_json_output(args.output, payload)
            print(f"Success! Inspection written to: {args.output}")
            return 0

        if args.command == "check-packagers":
            payload = check_packagers()
            write_json_output(args.output, payload)
            print(f"Success! Packager status written to: {args.output}")
            return 0

        if args.command == "plan-matrix":
            inspect_data = json.loads(args.inspect.read_text(encoding="utf-8"))
            config_data = json.loads(args.config.read_text(encoding="utf-8")) if args.config else None
            oses = [o.strip().lower() for o in args.oses.split(",") if o.strip()]
            payload = plan_matrix(inspect_data, oses, config_data, args.skip_incompatible)
            write_json_output(args.output, payload)
            print(f"Success! Matrix written to: {args.output}")
            return 0

        if args.command == "scaffold":
            matrix_data = json.loads(args.matrix.read_text(encoding="utf-8"))
            net_data = json.loads(args.network_policy.read_text(encoding="utf-8")) if args.network_policy else None
            payload = scaffold_installers(matrix_data, args.repo, args.target_dir, args.include_ci, args.force, net_data)
            write_json_output(args.output, payload)
            print(f"Success! Scaffold report written to: {args.output}")
            return 0

        if args.command == "scan-network":
            payload = scan_network(args.repo)
            write_json_output(args.output, payload)
            print(f"Success! Network policy written to: {args.output}")
            return 0

        if args.command == "sbom":
            matrix_data = json.loads(args.matrix.read_text(encoding="utf-8")) if args.matrix else None
            payload = generate_sbom(args.repo, matrix_data)
            write_json_output(args.output, payload)
            print(f"Success! SBOM written to: {args.output}")
            return 0

        if args.command == "verify":
            payload, code = verify_artifact(args.artifact, args.smoke_cmd, args.timeout)
            write_json_output(args.output, payload)
            if code != 0:
                print(f"Verification failed! Report written to: {args.output}", file=sys.stderr)
                return code
            print(f"Success! Verification report written to: {args.output}")
            return 0

    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
