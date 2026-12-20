#!/usr/bin/env python3
"""Stdlib-only spectral vibration (DFT/FFT), Nyquist check, and SI unit converter."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

# Linear scale factors to SI base units
_UNIT_TO_SI: dict[str, tuple[str, float]] = {
    "m": ("length", 1.0),
    "km": ("length", 1000.0),
    "cm": ("length", 0.01),
    "mm": ("length", 0.001),
    "ft": ("length", 0.3048),
    "mi": ("length", 1609.344),
    "m/s": ("speed", 1.0),
    "km/s": ("speed", 1000.0),
    "km/h": ("speed", 1.0 / 3.6),
    "mph": ("speed", 0.44704),
    "n": ("force", 1.0),
    "mn": ("force", 1e-3),
    "kn": ("force", 1000.0),
    "lbf": ("force", 4.4482216152605),
    "pa": ("pressure", 1.0),
    "kpa": ("pressure", 1000.0),
    "bar": ("pressure", 1e5),
    "psi": ("pressure", 6894.757293168361),
    "rad": ("angle", 1.0),
    "deg": ("angle", math.pi / 180.0),
}


def convert_units(value: float, from_unit: str, to_unit: str) -> dict[str, Any]:
    """Convert deterministic physical units (length, speed, force, pressure, angle, temp)."""
    src = from_unit.strip().lower()
    dst = to_unit.strip().lower()

    if src in ("k", "c") and dst in ("k", "c"):
        if src == dst:
            out = value
        elif src == "c":
            out = value + 273.15
        else:
            out = value - 273.15
        return {"value": value, "from": from_unit, "to": to_unit, "result": round(out, 6)}

    if src not in _UNIT_TO_SI or dst not in _UNIT_TO_SI:
        raise ValueError(f"Unsupported unit conversion: {from_unit} -> {to_unit}")
    dim_src, factor_src = _UNIT_TO_SI[src]
    dim_dst, factor_dst = _UNIT_TO_SI[dst]
    if dim_src != dim_dst:
        raise ValueError(f"Incompatible dimensions: {dim_src} ({from_unit}) vs {dim_dst} ({to_unit})")
    out = value * factor_src / factor_dst
    return {"value": value, "from": from_unit, "to": to_unit, "dimension": dim_src, "result": round(out, 8)}


def analyze_spectrum(
    samples: list[float],
    sample_rate_hz: float,
    top_k: int = 3,
    target_freq_hz: float | None = None,
) -> dict[str, Any]:
    """Compute Hann-windowed real DFT magnitude spectrum, dominant peaks, SNR, and Nyquist check."""
    n = len(samples)
    if n < 4 or sample_rate_hz <= 0:
        raise ValueError("Need at least 4 samples and positive sample_rate_hz")
    nyquist = 0.5 * sample_rate_hz
    if target_freq_hz is not None and target_freq_hz > nyquist:
        raise ValueError(f"Target frequency {target_freq_hz} Hz exceeds Nyquist limit {nyquist} Hz")

    mean = sum(samples) / n
    centered = [x - mean for x in samples]
    hann_weights = [0.5 * (1.0 - math.cos(2.0 * math.pi * i / (n - 1))) for i in range(n)]
    coherent_gain = sum(hann_weights) / n  # Harris (1978) DOI:10.1109/PROC.1978.10837 (~0.5)
    windowed = [centered[i] * hann_weights[i] for i in range(n)]

    half = n // 2
    bins: list[tuple[float, float]] = []
    for k in range(1, half + 1):
        angle_step = -2.0 * math.pi * k / n
        re = sum(windowed[t] * math.cos(angle_step * t) for t in range(n))
        im = sum(windowed[t] * math.sin(angle_step * t) for t in range(n))
        mag = (2.0 / (n * coherent_gain)) * math.hypot(re, im)
        freq = k * sample_rate_hz / n
        bins.append((freq, mag))

    sorted_bins = sorted(bins, key=lambda item: item[1], reverse=True)
    peaks = [{"freq_hz": round(f, 4), "amplitude": round(m, 6)} for f, m in sorted_bins[:top_k]]
    peak_mag = sorted_bins[0][1] if sorted_bins else 0.0
    noise_mags = [m for _, m in sorted_bins[top_k:]]
    noise_rms = math.sqrt(sum(m * m for m in noise_mags) / len(noise_mags)) if noise_mags else 1e-12
    snr_db = 20.0 * math.log10(max(peak_mag, 1e-12) / max(noise_rms, 1e-12))

    return {
        "sample_count": n,
        "sample_rate_hz": sample_rate_hz,
        "nyquist_hz": nyquist,
        "peaks": peaks,
        "snr_db": round(snr_db, 2),
    }


def _load_samples(raw_samples: str | None, file_path: str | None) -> list[float]:
    """Load numeric samples from --samples CSV string or a JSON/text file."""
    if raw_samples:
        return [float(x.strip()) for x in raw_samples.split(",") if x.strip()]
    if file_path:
        text = Path(file_path).read_text(encoding="utf-8").strip()
        if text.startswith("["):
            return [float(x) for x in json.loads(text)]
        return [float(x) for line in text.splitlines() for x in line.split(",") if x.strip()]
    raise ValueError("Provide --samples or --file")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Signal FFT & deterministic SI unit calculator.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_fft = sub.add_parser("fft-peaks")
    p_fft.add_argument("--samples")
    p_fft.add_argument("--file")
    p_fft.add_argument("--sample-rate-hz", type=float, required=True)
    p_fft.add_argument("--top-k", type=int, default=3)
    p_fft.add_argument("--target-freq-hz", type=float)

    p_u = sub.add_parser("convert-units")
    p_u.add_argument("--value", type=float, required=True)
    p_u.add_argument("--from", dest="from_unit", required=True)
    p_u.add_argument("--to", dest="to_unit", required=True)

    args = parser.parse_args(argv)
    if args.cmd == "fft-peaks":
        samples = _load_samples(args.samples, args.file)
        res = analyze_spectrum(samples, args.sample_rate_hz, args.top_k, args.target_freq_hz)
    else:
        res = convert_units(args.value, args.from_unit, args.to_unit)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
