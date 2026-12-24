
"""
CardioAI - Lead-wise ECG Explainability

Uses the trained One-vs-Rest Logistic Regression model
to estimate the contribution of each ECG lead to a
diagnostic superclass score.

This is model-based feature attribution, not clinical evidence.
"""

import numpy as np
import pandas as pd

from src.cardioai.models.baseline import extract_ecg_features


LEAD_NAMES = [
    "I", "II", "III", "AVR", "AVL", "AVF",
    "V1", "V2", "V3", "V4", "V5", "V6"
]

FEATURES_PER_LEAD = 11


def explain_record(signal, model_bundle, class_name=None):
    """
    Calculate lead-wise contributions for one ECG recording.

    Parameters
    ----------
    signal : numpy array
        ECG signal with shape (samples, 12).

    model_bundle : dict
        Saved CardioAI model bundle.

    class_name : str, optional
        Diagnostic superclass to explain.
        If omitted, the highest-probability class is used.

    Returns
    -------
    dict
        Prediction information and lead-wise contributions.
    """

    signal = np.asarray(signal, dtype=np.float64)

    if signal.ndim != 2:
        raise ValueError("ECG signal must be a 2D array.")

    if signal.shape[1] != 12 and signal.shape[0] == 12:
        signal = signal.T

    if signal.shape[1] != 12:
        raise ValueError(
            f"Expected 12 ECG leads, received {signal.shape}"
        )

    # Extract the same 132 features used during training.
    features = extract_ecg_features(signal).reshape(1, -1)

    model = model_bundle["model"]
    classes = list(model_bundle["classes"])
    thresholds = np.asarray(model_bundle["thresholds"])

    # Obtain model probabilities.
    probabilities = model.predict_proba(features)[0]

    predicted_indices = np.where(
        probabilities >= thresholds
    )[0]

    predicted_classes = [
        classes[index] for index in predicted_indices
    ]

    # Select the class to explain.
    if class_name is None:
        class_index = int(np.argmax(probabilities))
    else:
        if class_name not in classes:
            raise ValueError(
                f"Unknown class: {class_name}. "
                f"Available classes: {classes}"
            )
        class_index = classes.index(class_name)

    selected_class = classes[class_index]

    # Access the trained pipeline components.
    scaler = model.named_steps["scaler"]
    classifier = model.named_steps["classifier"]

    # Standardize features exactly as during training.
    scaled_features = scaler.transform(features)[0]

    # Get the corresponding One-vs-Rest estimator.
    estimator = classifier.estimators_[class_index]

    coefficients = estimator.coef_.ravel()

    # Linear contributions in the estimator's logit space.
    feature_contributions = scaled_features * coefficients

    results = []

    for lead_index, lead_name in enumerate(LEAD_NAMES):

        start = lead_index * FEATURES_PER_LEAD
        end = start + FEATURES_PER_LEAD

        lead_contributions = feature_contributions[start:end]

        signed_contribution = float(
            np.sum(lead_contributions)
        )

        contribution_magnitude = float(
            np.sum(np.abs(lead_contributions))
        )

        results.append({
            "Lead": lead_name,
            "Signed Contribution": signed_contribution,
            "Contribution Magnitude": contribution_magnitude
        })

    results_df = pd.DataFrame(results)

    total_magnitude = results_df[
        "Contribution Magnitude"
    ].sum()

    if total_magnitude > 0:
        results_df["Importance (%)"] = (
            results_df["Contribution Magnitude"]
            / total_magnitude
        ) * 100
    else:
        results_df["Importance (%)"] = 0.0

    results_df = results_df.sort_values(
        "Importance (%)",
        ascending=False
    ).reset_index(drop=True)

    return {
        "explained_class": selected_class,
        "class_probability": float(probabilities[class_index]),
        "threshold": float(thresholds[class_index]),
        "predicted_classes": predicted_classes,
        "all_probabilities": {
            classes[i]: float(probabilities[i])
            for i in range(len(classes))
        },
        "lead_importance": results_df
    }
