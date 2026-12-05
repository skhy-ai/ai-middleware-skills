from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from docs_link_audit import audit_markdown_links


def test_detects_broken_relative_link_and_ignores_external(tmp_path: Path):
    (tmp_path / "target.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "README.md").write_text(
        "[PDF](target.pdf#page=2) [Web](https://example.com) [Missing](docs/nope.md)",
        encoding="utf-8",
    )
    res = audit_markdown_links(tmp_path)
    assert res["valid"] is False
    assert len(res["broken_links"]) == 1
    assert res["broken_links"][0]["target"] == "docs/nope.md"
