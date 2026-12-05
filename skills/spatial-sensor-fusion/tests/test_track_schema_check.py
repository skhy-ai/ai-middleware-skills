from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from track_schema_check import validate_tracks


def test_valid_tracks_pass():
    res = validate_tracks([
        {"track_id": "T-1", "timestamp": "2026-12-06T00:00:00Z", "confidence": 0.92, "lat": 3.14, "lon": 101.68, "sensor_sources": ["eo_ir", "radar"]}
    ])
    assert res["valid"] is True


def test_invalid_confidence_and_missing_fields():
    res = validate_tracks([{"track_id": "T-2", "confidence": 1.5, "sensor_sources": []}])
    assert res["valid"] is False
    assert len(res["errors"]) >= 3
