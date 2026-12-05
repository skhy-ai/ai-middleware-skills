from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from aero_calc import flow_regime


def test_transonic_regime():
    res = flow_regime(300.0, 288.15, chord_m=1.0)
    assert res["regime"] == "transonic"
    assert 0.85 <= res["mach"] <= 0.92


def test_rejects_negative_temp():
    with pytest.raises(ValueError):
        flow_regime(100.0, -5.0)
