from pathlib import Path
import math
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from signal_calc import analyze_spectrum, convert_units


def test_fft_peaks_detects_dominant_sine():
    fs = 100.0
    n = 100
    freq_hz = 15.0
    samples = [math.sin(2.0 * math.pi * freq_hz * t / fs) for t in range(n)]
    res = analyze_spectrum(samples, sample_rate_hz=fs, top_k=2, target_freq_hz=15.0)
    assert res["nyquist_hz"] == 50.0
    assert abs(res["peaks"][0]["freq_hz"] - 15.0) <= 1.0
    assert 0.9 <= res["peaks"][0]["amplitude"] <= 1.05
    assert res["snr_db"] > 10.0


def test_fft_rejects_above_nyquist():
    with pytest.raises(ValueError):
        analyze_spectrum([0.0, 1.0, 0.0, -1.0], sample_rate_hz=100.0, target_freq_hz=60.0)


def test_convert_units_and_reject_incompatible():
    res = convert_units(7.75, "km/s", "m/s")
    assert res["result"] == 7750.0
    with pytest.raises(ValueError):
        convert_units(10.0, "km", "bar")
