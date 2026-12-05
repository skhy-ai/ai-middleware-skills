from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from security_posture_scan import scan_repo


def test_flags_unsafe_csp_and_iam_wildcard(tmp_path: Path):
    (tmp_path / "index.html").write_text(
        "<meta http-equiv='Content-Security-Policy' content=\"script-src 'self' 'unsafe-inline' 'unsafe-eval'\">",
        encoding="utf-8",
    )
    (tmp_path / "policy.json").write_text('{"Action": "*"}', encoding="utf-8")
    report = scan_repo(tmp_path)
    rules = {f["rule"] for f in report["findings"]}
    assert "csp-unsafe-eval" in rules
    assert "csp-unsafe-inline-script" in rules
    assert "iam-wildcard" in rules
    assert report["summary"]["errors"] == 1


def test_clean_repo_passes(tmp_path: Path):
    (tmp_path / "index.html").write_text(
        "<meta http-equiv='Content-Security-Policy' content=\"default-src 'self'; script-src 'self'\">",
        encoding="utf-8",
    )
    report = scan_repo(tmp_path)
    assert report["summary"]["total"] == 0
