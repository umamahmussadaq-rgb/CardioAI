"""Engineering-based ECG signal-quality indicators for CardioAI.

These indicators are heuristic screening measures, not clinically validated
signal-quality labels. Input ECG arrays must have shape (samples, leads).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.signal import butter, sosfiltfilt


def _safe_band_filter(signal: np.ndarray, fs: float, cutoff, btype: str) -> np.ndarray:
    """Apply a zero-phase Butterworth filter, with a safe short-signal fallback."""
    nyquist = fs / 2.0

    if isinstance(cutoff, tuple):
        normalized = (cutoff[0] / nyquist, cutoff[1] / nyquist)
    else:
        normalized = cutoff / nyquist

    if np.any(np.asarray(normalized) <= 0) or np.any(np.asarray(normalized) >= 1):
        raise ValueError("Filter cutoff frequencies must be between 0 and Nyquist.")

    sos = butter(3, normalized, btype=btype, output="sos")

    try:
        return sosfiltfilt(sos, signal)
    except ValueError:
        # For very short signals, return the original signal rather than failing.
        return signal.copy()


def assess_lead_quality(
    signal: np.ndarray,
    sampling_rate: float,
    lead_name: str = "Lead",
) -> dict:
    """Calculate heuristic quality indicators for one ECG lead."""
    x = np.asarray(signal, dtype=float).reshape(-1)

    if sampling_rate <= 0:
        raise ValueError("Sampling rate must be positive.")
    if x.size < max(20, int(sampling_rate)):
        raise ValueError("The ECG segment is too short for quality assessment.")

    finite_mask = np.isfinite(x)
    nonfinite_fraction = 1.0 - float(np.mean(finite_mask))

    if not np.any(finite_mask):
        return {
            "lead": lead_name,
            "quality_score": 0.0,
            "quality_status": "Poor",
            "baseline_ratio": 1.0,
            "high_frequency_ratio": 1.0,
            "flatline_fraction": 1.0,
            "nonfinite_fraction": 1.0,
            "amplitude_range": 0.0,
        }

    # Replace isolated NaN/Inf values by linear interpolation.
    if not np.all(finite_mask):
        indices = np.arange(x.size)
        x = np.interp(indices, indices[finite_mask], x[finite_mask])

    x = x - np.median(x)
    total_energy = float(np.mean(x ** 2)) + 1e-12

    # Baseline-wander proxy: energy below 0.5 Hz relative to total energy.
    baseline = _safe_band_filter(x, sampling_rate, 0.5, "lowpass")
    baseline_ratio = float(np.mean(baseline ** 2) / total_energy)

    # High-frequency-noise proxy: energy above 40 Hz relative to total energy.
    if sampling_rate / 2.0 > 40.0:
        high_component = _safe_band_filter(x, sampling_rate, 40.0, "highpass")
        high_frequency_ratio = float(
            np.mean(high_component ** 2) / total_energy
        )
    else:
        high_frequency_ratio = 0.0

    # Flatline proxy: proportion of adjacent differences near zero.
    differences = np.abs(np.diff(x))
    scale = float(np.std(x)) + 1e-12
    flatline_fraction = float(np.mean(differences < max(1e-8, scale * 1e-5)))

    amplitude_range = float(np.percentile(x, 99) - np.percentile(x, 1))

    # Transparent heuristic penalties; this is not a trained SQI model.
    baseline_penalty = min(baseline_ratio / 0.50, 1.0) * 30.0
    highfreq_penalty = min(high_frequency_ratio / 0.50, 1.0) * 30.0
    flatline_penalty = min(flatline_fraction / 0.20, 1.0) * 25.0
    nonfinite_penalty = min(nonfinite_fraction / 0.05, 1.0) * 15.0

    score = float(np.clip(
        100.0 - baseline_penalty - highfreq_penalty
        - flatline_penalty - nonfinite_penalty,
        0.0, 100.0
    ))

    if score >= 75:
        status = "Good"
    elif score >= 50:
        status = "Moderate"
    else:
        status = "Review"

    return {
        "lead": lead_name,
        "quality_score": round(score, 2),
        "quality_status": status,
        "baseline_ratio": round(baseline_ratio, 5),
        "high_frequency_ratio": round(high_frequency_ratio, 5),
        "flatline_fraction": round(flatline_fraction, 5),
        "nonfinite_fraction": round(nonfinite_fraction, 5),
        "amplitude_range": round(amplitude_range, 5),
    }


def assess_all_leads(
    signal: np.ndarray,
    lead_names: list[str] | tuple[str, ...],
    sampling_rate: float,
) -> pd.DataFrame:
    """Assess each lead in a samples-by-leads ECG matrix."""
    ecg = np.asarray(signal, dtype=float)

    if ecg.ndim != 2:
        raise ValueError(
            "ECG signal must be a 2D array with shape (samples, leads)."
        )
    if ecg.shape[1] != len(lead_names):
        raise ValueError(
            f"Signal has {ecg.shape[1]} columns but "
            f"{len(lead_names)} lead names were supplied."
        )

    results = [
        assess_lead_quality(ecg[:, index], sampling_rate, str(name))
        for index, name in enumerate(lead_names)
    ]
    return pd.DataFrame(results)
