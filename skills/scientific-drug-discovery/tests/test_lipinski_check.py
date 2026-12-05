from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from lipinski_check import check_descriptors


def test_aspirin_like_passes():
    res = check_descriptors(mw=180.16, clogp=1.2, hbd=1, hba=4, tpsa=63.6, rotbonds=3)
    assert res["ro5_pass"] is True
    assert res["veber_pass"] is True


def test_large_molecule_fails():
    res = check_descriptors(mw=720.0, clogp=6.2, hbd=7, hba=12, tpsa=180.0, rotbonds=14)
    assert res["ro5_pass"] is False
    assert res["veber_pass"] is False
