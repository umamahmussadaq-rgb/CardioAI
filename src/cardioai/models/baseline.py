
"""
CardioAI - Baseline ECG Classification Model

PTB-XL multi-label classification using:
- 12-lead ECG recordings
- Five diagnostic superclasses
- Engineered statistical signal features
- Patient-independent PTB-XL folds
- One-vs-Rest Logistic Regression
"""

import ast
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.multiclass import OneVsRestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.metrics import (
    f1_score,
    classification_report,
    precision_recall_curve
)

from src.cardioai.data.ptbxl_loader import PTBXLDataset


# ---------------------------------------------------------
# 1. PROJECT PATHS AND SETTINGS
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATASET_DIR = PROJECT_ROOT / "data" / "ptb-xl"
STATEMENTS_FILE = DATASET_DIR / "scp_statements.csv"

OUTPUT_DIR = PROJECT_ROOT / "artifacts"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

MODEL_FILE = OUTPUT_DIR / "cardioai_baseline.joblib"

CLASS_NAMES = ["NORM", "MI", "STTC", "CD", "HYP"]


# ---------------------------------------------------------
# 2. ECG FEATURE EXTRACTION
# ---------------------------------------------------------

def extract_ecg_features(signal):
    """
    Extract statistical features from each ECG lead.

    Expected signal shape: (samples, 12 leads).
    """

    signal = np.asarray(signal, dtype=np.float64)

    if signal.ndim != 2:
        raise ValueError("ECG signal must be a 2D array.")

    if signal.shape[1] != 12 and signal.shape[0] == 12:
        signal = signal.T

    if signal.shape[1] != 12:
        raise ValueError(
            f"Expected 12 ECG leads, received shape {signal.shape}"
        )

    features = []

    for lead_index in range(12):

        lead = signal[:, lead_index]
        lead = lead[np.isfinite(lead)]

        if len(lead) == 0:
            lead = np.zeros(1)

        mean = np.mean(lead)
        std = np.std(lead)

        if std < 1e-10:
            std = 1e-10

        centered = lead - mean

        skewness = np.mean(centered ** 3) / (std ** 3)
        kurtosis = np.mean(centered ** 4) / (std ** 4) - 3

        lead_features = [
            mean,
            std,
            np.min(lead),
            np.max(lead),
            np.sqrt(np.mean(lead ** 2)),
            np.ptp(lead),
            np.median(lead),
            np.percentile(lead, 25),
            np.percentile(lead, 75),
            skewness,
            kurtosis
        ]

        features.extend(lead_features)

    return np.nan_to_num(
        np.asarray(features, dtype=np.float64),
        nan=0.0,
        posinf=0.0,
        neginf=0.0
    )


# ---------------------------------------------------------
# 3. DIAGNOSTIC LABEL MAPPING
# ---------------------------------------------------------

def load_diagnostic_mapping():

    if not STATEMENTS_FILE.exists():
        raise FileNotFoundError(
            f"Missing SCP statements file: {STATEMENTS_FILE}"
        )

    statements = pd.read_csv(
        STATEMENTS_FILE,
        index_col=0
    )

    if "diagnostic_class" not in statements.columns:
        raise ValueError(
            "diagnostic_class column not found in SCP statements."
        )

    mapping = {}

    for code, row in statements.iterrows():

        diagnostic_class = row["diagnostic_class"]

        if (
            pd.notna(diagnostic_class)
            and diagnostic_class in CLASS_NAMES
        ):
            mapping[str(code)] = diagnostic_class

    return mapping


def extract_labels(scp_codes, mapping):

    if isinstance(scp_codes, str):
        scp_codes = ast.literal_eval(scp_codes)

    if not isinstance(scp_codes, dict):
        return []

    labels = set()

    for code in scp_codes.keys():

        superclass = mapping.get(str(code))

        if superclass is not None:
            labels.add(superclass)

    return sorted(labels)


# ---------------------------------------------------------
# 4. PREPARE PTB-XL DATASET
# ---------------------------------------------------------

def prepare_dataset(dataset):

    metadata = dataset.get_metadata().reset_index(drop=True)

    required_columns = [
        "ecg_id",
        "strat_fold",
        "scp_codes"
    ]

    for column in required_columns:
        if column not in metadata.columns:
            raise ValueError(
                f"Required metadata column missing: {column}"
            )

    mapping = load_diagnostic_mapping()

    features = []
    labels = []
    folds = []
    record_ids = []

    print("\nPreparing PTB-XL recordings...")

    for index, row in metadata.iterrows():

        current_labels = extract_labels(
            row["scp_codes"],
            mapping
        )

        # Exclude records without mapped diagnostic labels.
        if not current_labels:
            continue

        record = dataset.get_record(index=int(index))

        signal_features = extract_ecg_features(
            record["signal"]
        )

        features.append(signal_features)
        labels.append(current_labels)
        folds.append(int(row["strat_fold"]))
        record_ids.append(int(row["ecg_id"]))

        if len(features) % 1000 == 0:
            print(
                f"Processed {len(features)} recordings..."
            )

    if not features:
        raise RuntimeError(
            "No labelled ECG recordings were loaded."
        )

    X = np.asarray(features, dtype=np.float32)

    y_encoder = MultiLabelBinarizer(
        classes=CLASS_NAMES
    )

    y = y_encoder.fit_transform(labels)

    folds = np.asarray(folds)

    print("\nDataset preparation completed.")
    print("Feature matrix:", X.shape)
    print("Label matrix:", y.shape)

    return X, y, folds, record_ids, y_encoder.classes_


# ---------------------------------------------------------
# 5. THRESHOLD SELECTION USING VALIDATION DATA
# ---------------------------------------------------------

def select_thresholds(model, X_val, y_val):

    probabilities = model.predict_proba(X_val)

    thresholds = []

    for class_index in range(y_val.shape[1]):

        true_labels = y_val[:, class_index]

        if len(np.unique(true_labels)) < 2:
            thresholds.append(0.5)
            continue

        precision, recall, candidate_thresholds = (
            precision_recall_curve(
                true_labels,
                probabilities[:, class_index]
            )
        )

        if len(candidate_thresholds) == 0:
            thresholds.append(0.5)
            continue

        denominator = precision[:-1] + recall[:-1]

        f1_values = np.divide(
            2 * precision[:-1] * recall[:-1],
            denominator,
            out=np.zeros_like(denominator),
            where=denominator != 0
        )

        best_index = int(np.argmax(f1_values))

        thresholds.append(
            float(candidate_thresholds[best_index])
        )

    return np.asarray(thresholds)


# ---------------------------------------------------------
# 6. TRAIN AND EVALUATE BASELINE MODEL
# ---------------------------------------------------------

def train_baseline():

    print("\nLoading PTB-XL dataset...")

    dataset = PTBXLDataset(sampling_rate=500)

    X, y, folds, record_ids, classes = prepare_dataset(
        dataset
    )

    # Official patient-independent PTB-XL folds.
    train_mask = np.isin(folds, range(1, 9))
    val_mask = folds == 9
    test_mask = folds == 10

    if not train_mask.any() or not val_mask.any() or not test_mask.any():
        raise RuntimeError(
            "Training, validation or test split is empty."
        )

    X_train, y_train = X[train_mask], y[train_mask]
    X_val, y_val = X[val_mask], y[val_mask]
    X_test, y_test = X[test_mask], y[test_mask]

    print("\nPatient-independent data split:")
    print("Training recordings:", len(X_train))
    print("Validation recordings:", len(X_val))
    print("Testing recordings:", len(X_test))

    print("\nTraining baseline classifier...")

    model = Pipeline([
        ("scaler", StandardScaler()),
        (
            "classifier",
            OneVsRestClassifier(
                LogisticRegression(
                    max_iter=1000,
                    class_weight="balanced",
                    solver="liblinear"
                )
            )
        )
    ])

    model.fit(X_train, y_train)

    print("\nSelecting classification thresholds...")

    thresholds = select_thresholds(
        model,
        X_val,
        y_val
    )

    probabilities = model.predict_proba(X_test)

    predictions = (
        probabilities >= thresholds
    ).astype(int)

    print("\nTEST RESULTS")
    print("------------------------------")

    macro_f1 = f1_score(
        y_test,
        predictions,
        average="macro",
        zero_division=0
    )

    print(f"Macro F1-score: {macro_f1:.4f}")

    print("\nClassification report:")

    report = classification_report(
        y_test,
        predictions,
        target_names=list(classes),
        zero_division=0
    )

    print(report)

    # Save the trained model and its configuration.
    model_bundle = {
        "model": model,
        "classes": list(classes),
        "thresholds": thresholds,
        "feature_count": X.shape[1],
        "sampling_rate": 500,
        "training_folds": list(range(1, 9)),
        "validation_fold": 9,
        "test_fold": 10
    }

    joblib.dump(
        model_bundle,
        MODEL_FILE
    )

    print("\nModel saved successfully:")
    print(MODEL_FILE)

    results = {
        "macro_f1": float(macro_f1),
        "classes": list(classes),
        "thresholds": thresholds.tolist(),
        "test_recordings": int(len(X_test))
    }

    results_file = OUTPUT_DIR / "baseline_results.json"

    with open(results_file, "w") as file:
        json.dump(results, file, indent=4)

    print("Results saved to:", results_file)


# ---------------------------------------------------------
# 7. MAIN
# ---------------------------------------------------------

if __name__ == "__main__":

    train_baseline()
