from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from orbit_calc import hohmann_transfer, vleo_drag_propulsion_budget


def test_leo_to_geo_hohmann():
    res = hohmann_transfer(6778.0, 42164.0)
    assert 3.8 <= res["total_dv_km_s"] <= 4.0
    assert 18000 <= res["transfer_time_s"] <= 20000


def test_rejects_non_positive_radius():
    with pytest.raises(ValueError):
        hohmann_transfer(-100.0, 7000.0)


def test_vleo_drag_propulsion_closure():
    res = vleo_drag_propulsion_budget(alt_km=220.0, area_m2=0.25, cd=2.2, thrust_mn=10.0, intake_area_m2=0.12)
    assert 7700 <= res["orbital_velocity_m_s"] <= 7850
    assert res["drag_mn"] > 0
    assert res["drag_compensated"] is True
    assert res["intake_mass_flow_mg_s"] > 0


def test_vleo_rejects_out_of_band_altitude():
    with pytest.raises(ValueError):
        vleo_drag_propulsion_budget(alt_km=900.0, area_m2=0.25)
