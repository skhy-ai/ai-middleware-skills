import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from i18n_asset_audit import audit_repo


def test_detects_missing_locale_keys_and_broken_images(tmp_path: Path):
    loc = tmp_path / "src" / "locales"
    loc.mkdir(parents=True)
    (loc / "en.json").write_text(json.dumps({"nav": {"home": "Home", "pricing": "Pricing"}}), encoding="utf-8")
    (loc / "ms.json").write_text(json.dumps({"nav": {"home": "Utama"}}), encoding="utf-8")
    (tmp_path / "App.tsx").write_text('<img src="/images/missing.png" />', encoding="utf-8")

    report = audit_repo(tmp_path, loc)
    assert report["locales"]["missing_keys"]["ms"] == ["nav.pricing"]
    assert "/images/missing.png" in report["broken_local_images"]
    assert report["issues_found"] == 2


def test_clean_locales_and_existing_image_pass(tmp_path: Path):
    loc = tmp_path / "src" / "locales"
    loc.mkdir(parents=True)
    (loc / "en.json").write_text(json.dumps({"hello": "Hello"}), encoding="utf-8")
    (loc / "fr.json").write_text(json.dumps({"hello": "Bonjour"}), encoding="utf-8")
    img = tmp_path / "public" / "images" / "logo.png"
    img.parent.mkdir(parents=True)
    img.write_bytes(b"png")
    (tmp_path / "App.tsx").write_text('<img src="/images/logo.png" />', encoding="utf-8")

    report = audit_repo(tmp_path, loc)
    assert report["issues_found"] == 0
