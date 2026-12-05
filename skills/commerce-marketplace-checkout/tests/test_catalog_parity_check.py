from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from catalog_parity_check import check_catalog


def test_valid_catalog_and_preset():
    products = [{"sku": "DRN-01", "name": "Scout", "price": 1200, "image": "/img/scout.png"}]
    presets = [{"id": "recon", "sku": "DRN-01"}]
    assert check_catalog(products, presets)["valid"] is True


def test_flags_orphan_preset_and_negative_price():
    products = [{"sku": "DRN-01", "name": "Scout", "price": -5, "image": ""}]
    presets = [{"id": "recon", "sku": "MISSING"}]
    res = check_catalog(products, presets)
    assert res["valid"] is False
    assert len(res["errors"]) == 3
