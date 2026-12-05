from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from eval_suite_scaffold import build_suite_manifest


def test_build_suite_all_modes():
    manifest = build_suite_manifest("core-eval", ["text", "vision", "multi-turn", "judge"])
    assert manifest["suite"] == "core-eval"
    assert len(manifest["probes"]) == 4
    assert {p["mode"] for p in manifest["probes"]} == {"text", "vision", "multi-turn", "judge"}


def test_rejects_invalid_modes():
    with pytest.raises(ValueError):
        build_suite_manifest("bad", ["unknown"])
