"""
CardioAI - ECG Robustness Evaluation

Evaluates the trained baseline model under:
1. One missing lead at a time.
2. One noisy lead at a time, at configurable noise levels.

The function returns:
    baseline: original prediction and scores
    summary: one row per perturbation
    details: one row per class per perturbation

This is a software research evaluation, not a clinical diagnostic tool.
"""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.cardioai.models.baseline import extract_ecg_features


PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODEL_FILE = PROJECT_ROOT / "artifacts" / "cardioai_baseline.joblib"

LEAD_NAMES = [
    "I", "II", "III", "aVR", "aVL", "aVF",
    "V1", "V2", "V3", "V4", "V5", "V6",
]


def validate_signal(signal):
    """Return an ECG array in (samples, 12 leads) format."""
    signal = np.asarray(signal, dtype=np.float64)

    if signal.ndim != 2:
        raise ValueError(
            f"ECG must be a 2D array; received shape {signal.shape}."
        )

    # Accept either (samples, leads) or (leads, samples).
    if signal.shape[1] != 12 and signal.shape[0] == 12:
        signal = signal.T

    if signal.shape[1] != 12:
        raise ValueError(
            "Expected 12 ECG leads. "
            f"Received shape {signal.shape}; expected (samples, 12)."
        )

    if signal.shape[0] < 2:
        raise ValueError("ECG signal must contain at least two samples.")

    if not np.isfinite(signal).all():
        raise ValueError("ECG contains NaN or infinite values.")

    return signal.copy()


def load_model_bundle(model_path=None):
    """Load the previously trained CardioAI model bundle."""
    path = Path(model_path) if model_path else MODEL_FILE

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    if not path.exists():
        raise FileNotFoundError(
            f"Trained model not found: {path}. "
            "Train the baseline model before running robustness tests."
        )

    bundle = joblib.load(path)

    required = {"model", "classes", "thresholds"}
    missing = required.difference(bundle.keys())
    if missing:
        raise KeyError(
            "Model bundle is missing required keys: "
            + ", ".join(sorted(missing))
        )

    if len(bundle["classes"]) != len(bundle["thresholds"]):
        raise ValueError(
            "The number of model classes does not match the thresholds."
        )

    return bundle


def get_prediction(signal, model_bundle):
    """Return class scores and threshold-selected superclass labels."""
    signal = validate_signal(signal)

    model = model_bundle["model"]
    classes = list(model_bundle["classes"])
    thresholds = np.asarray(
        model_bundle["thresholds"], dtype=float
    ).reshape(-1)

    features = np.asarray(
        extract_ecg_features(signal), dtype=float
    ).reshape(1, -1)

    scores = np.asarray(model.predict_proba(features)[0], dtype=float)

    if scores.shape[0] != len(classes):
        raise ValueError(
            "Model output count does not match the saved class list."
        )

    if thresholds.shape[0] != len(classes):
        raise ValueError(
            "Threshold count does not match the saved class list."
        )

    selected = scores >= thresholds
    predicted_classes = [
        classes[i] for i in range(len(classes)) if selected[i]
    ]

    return scores, predicted_classes


def run_robustness_test(
    signal,
    model_bundle=None,
    noise_levels=(0.5, 1.0, 2.0),
    random_state=42,
):
    """
    Compare the original prediction with single-lead perturbations.

    Each noise level is a multiple of that lead's standard deviation.
    """
    signal = validate_signal(signal)

    if model_bundle is None:
        model_bundle = load_model_bundle()

    noise_levels = tuple(float(x) for x in noise_levels)
    if not noise_levels or any(x < 0 for x in noise_levels):
        raise ValueError("noise_levels must contain non-negative values.")

    classes = list(model_bundle["classes"])
    rng = np.random.default_rng(random_state)

    original_scores, original_classes = get_prediction(
        signal, model_bundle
    )

    summary_rows = []
    detail_rows = []

    def evaluate_scenario(scenario, lead_name, modified_signal):
        scores, predicted_classes = get_prediction(
            modified_signal, model_bundle
        )

        mean_change = float(
            np.mean(np.abs(scores - original_scores))
        )

        summary_rows.append({
            "Scenario": scenario,
            "Lead": lead_name,
            "Predicted classes": (
                ", ".join(predicted_classes)
                if predicted_classes else "None"
            ),
            "Mean absolute score change": mean_change,
            "Changed prediction": predicted_classes != original_classes,
        })

        for i, class_name in enumerate(classes):
            detail_rows.append({
                "Scenario": scenario,
                "Lead": lead_name,
                "Class": class_name,
                "Original score": float(original_scores[i]),
                "Modified score": float(scores[i]),
                "Absolute score change": float(
                    abs(scores[i] - original_scores[i])
                ),
            })

    # A. Replace one lead at a time with zeros.
    for lead_index, lead_name in enumerate(LEAD_NAMES):
        modified = signal.copy()
        modified[:, lead_index] = 0.0

        evaluate_scenario(
            "Missing lead", lead_name, modified
        )

    # B. Add Gaussian noise to one lead at a time.
    for lead_index, lead_name in enumerate(LEAD_NAMES):
        original_lead = signal[:, lead_index]
        lead_std = float(np.std(original_lead))

        for noise_level in noise_levels:
            modified = signal.copy()
            noise = rng.normal(
                loc=0.0,
                scale=lead_std * noise_level,
                size=original_lead.shape,
            )
            modified[:, lead_index] = original_lead + noise

            evaluate_scenario(
                f"Noise x{noise_level:g}",
                lead_name,
                modified,
            )

    summary = pd.DataFrame(summary_rows)
    details = pd.DataFrame(detail_rows)

    baseline = {
        "Original predicted classes": (
            ", ".join(original_classes)
            if original_classes else "None"
        ),
        "Original scores": {
            class_name: float(original_scores[i])
            for i, class_name in enumerate(classes)
        },
    }

    return baseline, summary, details
