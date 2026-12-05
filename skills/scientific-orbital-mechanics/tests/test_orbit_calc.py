from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from orbit_calc import hohmann_transfer


def test_leo_to_geo_hohmann():
    res = hohmann_transfer(6778.0, 42164.0)
    assert 3.8 <= res["total_dv_km_s"] <= 4.0
    assert 18000 <= res["transfer_time_s"] <= 20000


def test_rejects_non_positive_radius():
    with pytest.raises(ValueError):
        hohmann_transfer(-100.0, 7000.0)
