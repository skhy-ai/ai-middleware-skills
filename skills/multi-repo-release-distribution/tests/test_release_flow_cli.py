"""Automated tests for multi-repo-release-distribution/scripts/release_flow_cli.py."""

from __future__ import annotations

import hashlib
import http.server
import json
import sys
import threading
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

import release_flow_cli  # noqa: E402


def test_preflight_detects_stale_lock(tmp_path: Path) -> None:
    core = tmp_path / "core"
    landing = tmp_path / "landing"
    (core / ".git").mkdir(parents=True)
    (landing / ".git").mkdir(parents=True)
    (landing / ".git" / "index.lock").write_text("", encoding="utf-8")

    out = tmp_path / "preflight.json"
    rc = release_flow_cli.main(
        [
            "preflight",
            "--repo",
            str(core),
            "--landing-repo",
            str(landing),
            "--output",
            str(out),
        ]
    )
    assert rc == 1
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["ok"] is False
    assert len(data["locks_found"]) == 1
    assert "repo-history-sanitizer" in data["delegated_checks"][0]


def test_preflight_passes_when_clean(tmp_path: Path) -> None:
    landing = tmp_path / "landing"
    (landing / ".git").mkdir(parents=True)

    out = tmp_path / "preflight_ok.json"
    rc = release_flow_cli.main(
        [
            "preflight",
            "--landing-repo",
            str(landing),
            "--output",
            str(out),
        ]
    )
    assert rc == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["ok"] is True
    assert data["locks_found"] == []


def test_harvest_multi_source_and_splits_oversized(tmp_path: Path) -> None:
    cli_src = tmp_path / "cli_dist"
    elec_src = tmp_path / "electron_dist"
    cli_src.mkdir()
    elec_src.mkdir()

    payload = b"A" * (3 * 1024 * 1024)  # 3 MiB
    (cli_src / "big-installer.exe").write_bytes(payload)
    (elec_src / "AI-Middleware-Studio.dmg").write_bytes(b"dmg-bytes")

    dest = tmp_path / "stage"
    manifest_path = tmp_path / "harvest.json"
    rc = release_flow_cli.main(
        [
            "harvest",
            "--source",
            f"cli={cli_src}",
            "--source",
            f"electron={elec_src}",
            "--dest-dir",
            str(dest),
            "--split-threshold-mb",
            "2",
            "--chunk-mb",
            "1",
            "--output",
            str(manifest_path),
        ]
    )
    assert rc == 0
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["artifact_count"] == 2

    big = next(a for a in manifest["artifacts"] if a["component"] == "cli")
    assert big["split"] is True
    assert len(big["parts"]) == 3
    assert big["sha256"] == hashlib.sha256(payload).hexdigest()
    assert (dest / "cli" / "REASSEMBLE.md").exists()

    elec = next(a for a in manifest["artifacts"] if a["component"] == "electron")
    assert elec["split"] is False
    assert elec["name"] == "AI-Middleware-Studio.dmg"


def test_stage_publish_hybrid_avoids_collisions_and_preserves_components(tmp_path: Path) -> None:
    landing = tmp_path / "landing"
    landing.mkdir()
    small_file = tmp_path / "demo.webm"
    cli_setup = tmp_path / "cli_setup.exe"
    elec_setup = tmp_path / "elec_setup.exe"
    small_file.write_bytes(b"s" * 100)
    cli_setup.write_bytes(b"c" * (2 * 1024 * 1024))
    elec_setup.write_bytes(b"e" * (2 * 1024 * 1024))

    harvest_manifest = tmp_path / "harvest.json"
    harvest_manifest.write_text(
        json.dumps(
            {
                "dest_dir": str(tmp_path / "stage"),
                "artifacts": [
                    {
                        "component": "media",
                        "name": "demo.webm",
                        "rel_path": "demo.webm",
                        "path": str(small_file),
                        "bytes": small_file.stat().st_size,
                        "sha256": "aaa",
                        "split": False,
                        "parts": [],
                    },
                    {
                        "component": "cli",
                        "name": "setup.exe",
                        "rel_path": "win/setup.exe",
                        "path": str(cli_setup),
                        "bytes": cli_setup.stat().st_size,
                        "sha256": "bbb",
                        "split": False,
                        "parts": [],
                    },
                    {
                        "component": "electron",
                        "name": "setup.exe",
                        "rel_path": "win/setup.exe",
                        "path": str(elec_setup),
                        "bytes": elec_setup.stat().st_size,
                        "sha256": "ccc",
                        "split": False,
                        "parts": [],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    plan_path = tmp_path / "plan.json"
    rc = release_flow_cli.main(
        [
            "stage-publish",
            "--mode",
            "hybrid",
            "--manifest",
            str(harvest_manifest),
            "--version",
            "0.3.0",
            "--landing-repo",
            str(landing),
            "--landing-repo-slug",
            "skhy-ai/ai-middleware-landing-page",
            "--release-repo-slug",
            "skhy-ai/ai-middleware",
            "--lfs-threshold-mb",
            "1",
            "--output",
            str(plan_path),
        ]
    )
    assert rc == 0
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    assert plan["executed"] is False
    assert plan["release_file_count"] == 2
    assert plan["lfs_item_count"] == 1

    by_comp = {p["component"]: p for p in plan["published"]}
    assert by_comp["cli"]["name"] == "cli-setup.exe"
    assert by_comp["cli"]["url"] == "https://github.com/skhy-ai/ai-middleware/releases/download/v0.3.0/cli-setup.exe"
    assert by_comp["electron"]["name"] == "electron-setup.exe"
    assert by_comp["electron"]["url"] == "https://github.com/skhy-ai/ai-middleware/releases/download/v0.3.0/electron-setup.exe"
    assert by_comp["media"]["channel"] == "lfs-worktree"
    assert (
        by_comp["media"]["url"]
        == "https://media.githubusercontent.com/media/skhy-ai/ai-middleware-landing-page/main/public/downloads/media/demo.webm"
    )


def test_verify_links_checks_head_and_prune_script(tmp_path: Path) -> None:
    serve_dir = tmp_path / "www"
    serve_dir.mkdir()
    body = b"binary-content-123"
    (serve_dir / "app.exe").write_bytes(body)

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(serve_dir), **kwargs)

        def log_message(self, format, *args):  # noqa: A002
            return

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        prune = tmp_path / "ensure-publish.js"
        prune.write_text('const p = "downloads/installers";\n', encoding="utf-8")
        plan = tmp_path / "plan.json"
        plan.write_text(
            json.dumps(
                {
                    "published": [
                        {
                            "component": "electron",
                            "name": "app.exe",
                            "url": f"http://127.0.0.1:{port}/app.exe",
                            "bytes": len(body),
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        out = tmp_path / "verify.json"
        rc = release_flow_cli.main(
            [
                "verify-links",
                "--manifest",
                str(plan),
                "--prune-script",
                str(prune),
                "--output",
                str(out),
            ]
        )
        assert rc == 0
        report = json.loads(out.read_text(encoding="utf-8"))
        assert report["ok"] is True
        assert report["checked_count"] == 1
        assert report["results"][0]["size_match"] is True
    finally:
        server.shutdown()
        server.server_close()
