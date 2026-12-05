from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from repo_sanitize import scan_staged_paths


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
