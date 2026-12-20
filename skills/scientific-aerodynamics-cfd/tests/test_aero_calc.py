from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from aero_calc import flow_regime, knudsen_regime


def test_transonic_regime():
    res = flow_regime(300.0, 288.15, chord_m=1.0)
    assert res["regime"] == "transonic"
    assert 0.85 <= res["mach"] <= 0.92


def test_rejects_negative_temp():
    with pytest.raises(ValueError):
        flow_regime(100.0, -5.0)


def test_knudsen_free_molecular_for_vleo():
    res = knudsen_regime(mean_free_path_m=150.0, char_length_m=0.5)
    assert res["rarefied_regime"] == "free-molecular"
    assert res["knudsen"] == 300.0


def test_knudsen_continuum():
    res = knudsen_regime(mean_free_path_m=6.8e-8, char_length_m=1.0)
    assert res["rarefied_regime"] == "continuum"
