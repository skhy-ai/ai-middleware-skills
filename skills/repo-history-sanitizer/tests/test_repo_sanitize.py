from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from repo_sanitize import (
    audit_repo,
    cleanup_repo,
    harden_lfs_repo,
    resolve_repos,
    scan_staged_paths,
)


def _init_git_repo(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(path), "init"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(path), "config", "user.email", "test@example.com"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(path), "config", "user.name", "Test"], check=True, capture_output=True)
    (path / "README.md").write_text("hello\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(path), "add", "README.md"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(path), "commit", "-m", "init"], check=True, capture_output=True)


def test_detects_secret_filenames_and_content(tmp_path: Path):
    (tmp_path / ".env.prod").write_text("SECRET=1", encoding="utf-8")
    (tmp_path / "cfg.py").write_text("KEY='-----BEGIN PRIVATE KEY-----'", encoding="utf-8")
    res = scan_staged_paths([".env.prod", "cfg.py"], tmp_path, max_bytes=1024 * 1024)
    assert ".env.prod" in res["secret_filenames"]
    assert any(item["type"] == "private_key" for item in res["secret_content"])


def test_detects_oversized_staged_file(tmp_path: Path):
    big = tmp_path / "installer.bin"
    big.write_bytes(b"x" * 2048)
    res = scan_staged_paths(["installer.bin"], tmp_path, max_bytes=1024)
    assert len(res["oversized_staged"]) == 1
    assert res["oversized_staged"][0]["path"] == "installer.bin"


def test_resolve_repos_workspace_and_explicit(tmp_path: Path):
    r1 = tmp_path / "repo-a"
    r2 = tmp_path / "repo-b"
    (r1 / ".git").mkdir(parents=True)
    (r2 / ".git").mkdir(parents=True)
    (tmp_path / "not-a-repo").mkdir()

    found = resolve_repos(repos=[str(r1)], workspace=str(tmp_path))
    assert found == [r1.resolve(), r2.resolve()]


def test_audit_cleanup_and_harden_lfs(tmp_path: Path):
    repo = tmp_path / "sample-repo"
    _init_git_repo(repo)

    audit = audit_repo(repo)
    assert audit["total_git_bytes"] > 0
    assert len(audit["worktrees"]) == 1

    dry = cleanup_repo(repo, execute=False, prune_now=True)
    assert dry["mode"] == "dry-run"
    assert "git gc --prune=now" in dry["planned_commands"]

    executed = cleanup_repo(repo, execute=True, prune_now=True)
    assert executed["mode"] == "executed"
    assert all(r["returncode"] == 0 for r in executed["command_results"])

    hardened = harden_lfs_repo(repo, prune_offset_days=2)
    assert hardened["mode"] == "applied"
    cfg = subprocess.run(
        ["git", "-C", str(repo), "config", "--local", "--get", "lfs.pruneoffsetdays"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert cfg.stdout.strip() == "2"
