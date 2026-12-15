"""Automated tests for cross-platform-installer scripts/installer_cli.py."""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pytest

SKILL_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

import installer_cli  # noqa: E402


def test_inspect_python_and_polyglot(tmp_path: Path) -> None:
    repo = tmp_path / "poly"
    repo.mkdir()
    (repo / "pyproject.toml").write_text(
        '[project]\nname = "demo-cli"\nversion = "1.2.3"\n'
        '[project.scripts]\ndemo = "demo_pkg.cli:main"\n'
        '[project.optional-dependencies]\ncpu = ["onnxruntime"]\nmlx = ["mlx"]\n',
        encoding="utf-8",
    )
    ui_dir = repo / "packages" / "ui"
    ui_dir.mkdir(parents=True)
    (ui_dir / "package.json").write_text(
        json.dumps({"name": "@demo/ui", "version": "1.2.3", "main": "dist/index.js"}),
        encoding="utf-8",
    )

    out = tmp_path / "inspect.json"
    rc = installer_cli.main(["inspect", "--repo", str(repo), "--output", str(out)])
    assert rc == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["primary_language"] == "python"
    assert data["is_polyglot"] is True
    assert data["bin_name"] == "demo"
    assert data["version"] == "1.2.3"
    assert data["components"][0]["extras"] == ["cpu", "mlx"]
    assert any(c["language"] == "node" and c["path"] == "packages/ui" for c in data["components"])


@pytest.mark.parametrize(
    ("manifest_name", "content", "expected_lang", "expected_extras"),
    [
        ("package.json", '{"name":"node-tool","version":"2.0.0","bin":{"nt":"bin.js"},"optionalDependencies":{"sharp":"^0.33"}}', "node", ["sharp"]),
        ("Cargo.toml", '[package]\nname = "rust-tool"\nversion = "0.4.0"\n[features]\ndefault = []\ncuda = []\n', "rust", ["cuda"]),
        ("go.mod", "module github.com/example/gotool\n\ngo 1.22\n", "go", []),
        ("CMakeLists.txt", "cmake_minimum_required(VERSION 3.20)\nproject(cpp_tool)\n", "cpp", []),
        ("MyTool.csproj", "<Project Sdk=\"Microsoft.NET.Sdk\"></Project>\n", "dotnet", []),
    ],
)
def test_inspect_multiple_languages(
    tmp_path: Path, manifest_name: str, content: str, expected_lang: str, expected_extras: list[str]
) -> None:
    repo = tmp_path / expected_lang
    repo.mkdir()
    (repo / manifest_name).write_text(content, encoding="utf-8")
    data = installer_cli.inspect_repo(repo)
    assert data["primary_language"] == expected_lang
    assert data["components"][0]["extras"] == expected_extras


def test_inspect_custom_fallback(tmp_path: Path) -> None:
    repo = tmp_path / "zig-like"
    repo.mkdir()
    (repo / "build.zig").write_text("// custom", encoding="utf-8")
    data = installer_cli.inspect_repo(repo)
    assert data["primary_language"] == "custom"


def test_plan_matrix_skip_vs_strict(tmp_path: Path) -> None:
    inspect_data = {
        "repo": str(tmp_path),
        "app_name": "demo",
        "bin_name": "demo",
        "version": "1.0.0",
        "components": [{"language": "python", "entrypoint": "main.py", "extras": ["mlx", "cpu"]}],
    }
    inspect_path = tmp_path / "inspect.json"
    inspect_path.write_text(json.dumps(inspect_data), encoding="utf-8")

    strict_out = tmp_path / "strict.json"
    rc_strict = installer_cli.main(
        ["plan-matrix", "--inspect", str(inspect_path), "--oses", "windows,macos,linux", "--output", str(strict_out)]
    )
    assert rc_strict == 1

    skip_out = tmp_path / "matrix.json"
    rc_skip = installer_cli.main(
        [
            "plan-matrix",
            "--inspect",
            str(inspect_path),
            "--oses",
            "windows,macos,linux",
            "--skip-incompatible",
            "--output",
            str(skip_out),
        ]
    )
    assert rc_skip == 0
    matrix = json.loads(skip_out.read_text(encoding="utf-8"))
    assert len(matrix["warnings"]) == 2
    assert all("mlx" in w for w in matrix["warnings"])
    assert any(t["os"] == "macos" and t["bundle"] == "mlx" for t in matrix["targets"])


def test_scaffold_respects_existing_without_force(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "go.mod").write_text("module example.com/hello\n", encoding="utf-8")

    inspect_out = tmp_path / "inspect.json"
    matrix_out = tmp_path / "matrix.json"
    scaffold_out = tmp_path / "scaffold.json"
    target_dir = repo / "scripts" / "installers"

    assert installer_cli.main(["inspect", "--repo", str(repo), "--output", str(inspect_out)]) == 0
    assert installer_cli.main(["plan-matrix", "--inspect", str(inspect_out), "--oses", "windows,macos,linux", "--output", str(matrix_out)]) == 0
    assert installer_cli.main([
        "scaffold", "--matrix", str(matrix_out), "--repo", str(repo),
        "--target-dir", str(target_dir), "--include-ci", "--output", str(scaffold_out),
    ]) == 0

    report1 = json.loads(scaffold_out.read_text(encoding="utf-8"))
    assert len(report1["created"]) == 8
    assert report1["skipped"] == []
    assert (repo / ".github" / "workflows" / "release-installers.yml").is_file()

    # Re-run without --force -> all 8 skipped
    assert installer_cli.main([
        "scaffold", "--matrix", str(matrix_out), "--repo", str(repo),
        "--target-dir", str(target_dir), "--include-ci", "--output", str(scaffold_out),
    ]) == 0
    report2 = json.loads(scaffold_out.read_text(encoding="utf-8"))
    assert report2["created"] == []
    assert len(report2["skipped"]) == 8


def test_check_packagers_and_verify_zip(tmp_path: Path) -> None:
    pack_out = tmp_path / "packagers.json"
    assert installer_cli.main(["check-packagers", "--output", str(pack_out)]) == 0
    pack_data = json.loads(pack_out.read_text(encoding="utf-8"))
    assert pack_data["host_os"] in ("windows", "macos", "linux")
    assert "firewall" in pack_data["policy_notice"].lower()

    # Create a zip containing a standalone python script / echo check
    zip_path = tmp_path / "sample.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("hello.py", "print('ok')\n")

    verify_out = tmp_path / "verify.json"
    rc = installer_cli.main([
        "verify",
        "--artifact",
        str(zip_path),
        "--smoke-cmd",
        f'"{sys.executable}" hello.py',
        "--output",
        str(verify_out),
    ])
    assert rc == 0
    v_data = json.loads(verify_out.read_text(encoding="utf-8"))
    assert v_data["smoke_passed"] is True
    assert len(v_data["sha256"]) == 64
    assert "ok" in v_data["stdout_tail"]


def test_scan_network_sbom_and_scaffold_firewall(tmp_path: Path) -> None:
    repo = tmp_path / "svc_repo"
    repo.mkdir()
    (repo / "pyproject.toml").write_text(
        '[project]\nname = "svc-app"\nversion = "1.0.0"\ndependencies = ["fastapi>=0.110"]\n',
        encoding="utf-8",
    )
    (repo / "server.py").write_text(
        'import uvicorn\nPORT = 8088\nUPDATE_URL = "https://api.github.com/repos/org/svc/releases"\n'
        'API_URL = "https://updates.example.com/skip"\nLOCAL = "http://localhost:8088"\n'
        'TELEM = "https://metrics.svccloud.io/ingest"\n',
        encoding="utf-8",
    )
    (repo / "Dockerfile").write_text("FROM python:3.12\nEXPOSE 9090\n", encoding="utf-8")

    net_out = tmp_path / "network-policy.json"
    assert installer_cli.main(["scan-network", "--repo", str(repo), "--output", str(net_out)]) == 0
    net_data = json.loads(net_out.read_text(encoding="utf-8"))
    assert net_data["default_mode"] == "restricted-allowlist"
    assert 8088 in net_data["inbound_ports"]
    assert 9090 in net_data["inbound_ports"]
    hosts = {h["host"]: h["category"] for h in net_data["outbound_allowlist"]}
    assert hosts.get("api.github.com") == "update-or-download"
    assert hosts.get("metrics.svccloud.io") == "remote-api"
    assert "updates.example.com" not in hosts
    assert "localhost" not in hosts

    inspect_out = tmp_path / "inspect.json"
    matrix_out = tmp_path / "matrix.json"
    scaffold_out = tmp_path / "scaffold.json"
    sbom_out = tmp_path / "sbom.json"
    assert installer_cli.main(["inspect", "--repo", str(repo), "--output", str(inspect_out)]) == 0
    assert installer_cli.main(["plan-matrix", "--inspect", str(inspect_out), "--oses", "windows,macos,linux", "--output", str(matrix_out)]) == 0
    assert installer_cli.main([
        "scaffold", "--matrix", str(matrix_out), "--network-policy", str(net_out),
        "--repo", str(repo), "--target-dir", str(repo / "scripts" / "installers"),
        "--include-ci", "--output", str(scaffold_out),
    ]) == 0
    assert installer_cli.main(["sbom", "--repo", str(repo), "--matrix", str(matrix_out), "--output", str(sbom_out)]) == 0

    sbom_data = json.loads(sbom_out.read_text(encoding="utf-8"))
    assert sbom_data["bomFormat"] == "CycloneDX"
    assert any(c["name"] == "fastapi" for c in sbom_data["components"])

    nsi_text = (repo / "scripts" / "installers" / "windows" / "wizard.nsi").read_text(encoding="utf-8")
    assert "8088,9090" in nsi_text
    assert "Restricted Allowlist" in nsi_text
    linux_text = (repo / "scripts" / "installers" / "linux" / "build_linux.sh").read_text(encoding="utf-8")
    assert "8088,9090" in linux_text
    assert "/etc/systemd/system/svc-app.service" in linux_text


def test_check_packagers_per_os_matrix(tmp_path: Path) -> None:
    pack_out = tmp_path / "packagers.json"
    assert installer_cli.main(["check-packagers", "--output", str(pack_out)]) == 0
    data = json.loads(pack_out.read_text(encoding="utf-8"))
    # Per-OS matrix is always reported, independent of host OS.
    assert set(data["packagers_by_os"]) == {"windows", "macos", "linux"}
    assert set(data["local_buildable"]) == {"windows", "macos", "linux"}
    host = data["host_os"]
    # Only the host OS can be locally buildable, and only with its packager present.
    assert data["local_buildable"][host] == data["packagers_by_os"][host]["present"]
    for target_os, buildable in data["local_buildable"].items():
        if target_os != host:
            assert buildable is False
    # Legacy host-relative semantics preserved.
    assert data["all_ready"] == (len(data["missing"]) == 0)


def test_plan_matrix_cost_fields(tmp_path: Path) -> None:
    inspect_data = {
        "repo": str(tmp_path),
        "app_name": "demo",
        "bin_name": "demo",
        "version": "1.0.0",
        "components": [{"language": "python", "entrypoint": "main.py", "extras": ["cpu"]}],
    }
    inspect_path = tmp_path / "inspect.json"
    inspect_path.write_text(json.dumps(inspect_data), encoding="utf-8")
    matrix_out = tmp_path / "matrix.json"
    assert installer_cli.main([
        "plan-matrix", "--inspect", str(inspect_path), "--oses", "windows,macos,linux",
        "--output", str(matrix_out),
    ]) == 0
    matrix = json.loads(matrix_out.read_text(encoding="utf-8"))
    expected = {
        "windows": ("windows-latest", 2),
        "macos": ("macos-latest", 10),
        "linux": ("ubuntu-latest", 1),
    }
    assert matrix["host_os"] in expected
    assert isinstance(matrix["ci_cost_notes"], list)
    for target in matrix["targets"]:
        runner, multiplier = expected[target["os"]]
        assert target["runner"] == runner
        assert target["billable_multiplier"] == multiplier
        assert target["build_location"] in ("local", "ci-runner")
        assert (target["build_location"] == "local") == (target["os"] == matrix["host_os"])


def test_scaffold_ci_cost_guards(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "go.mod").write_text("module example.com/hello\n", encoding="utf-8")
    inspect_out = tmp_path / "inspect.json"
    matrix_out = tmp_path / "matrix.json"
    scaffold_out = tmp_path / "scaffold.json"
    assert installer_cli.main(["inspect", "--repo", str(repo), "--output", str(inspect_out)]) == 0
    assert installer_cli.main(["plan-matrix", "--inspect", str(inspect_out), "--oses", "windows,macos,linux", "--output", str(matrix_out)]) == 0
    assert installer_cli.main([
        "scaffold", "--matrix", str(matrix_out), "--repo", str(repo),
        "--target-dir", str(repo / "scripts" / "installers"), "--include-ci",
        "--output", str(scaffold_out),
    ]) == 0
    wf = (repo / ".github" / "workflows" / "release-installers.yml").read_text(encoding="utf-8")
    # Anti-stacking concurrency guard.
    assert "concurrency:" in wf
    assert "cancel-in-progress: true" in wf
    # Per-OS dispatch inputs (skipped jobs bill 0).
    assert "inputs.os" in wf and "inputs.bundle" in wf
    # Job timeouts replace GitHub's 360-minute default.
    assert "timeout-minutes: 45" in wf  # windows
    assert "timeout-minutes: 30" in wf  # macos
    assert "timeout-minutes: 60" in wf  # linux
    # Artifact hygiene: short retention, fail loudly on missing outputs.
    assert "retention-days: 7" in wf
    assert "if-no-files-found: error" in wf
    # Publish job tolerates skipped (filtered-out) build jobs but not failures.
    assert "always() && !cancelled()" in wf
    assert "needs.build-windows.result" in wf

