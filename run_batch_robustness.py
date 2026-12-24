"""
CardioAI - Dataset-level robustness evaluation on PTB-XL fold 10.

Run from the CardioAI project root:
    .\.venv\Scripts\python.exe run_batch_robustness.py

By default, evaluates the first 100 eligible records in official fold 10.
After checking the outputs, set MAX_TEST_RECORDS = None to evaluate
the complete fold 10.

Outputs are saved in artifacts/robustness/:
    robustness_record_summary.csv
    robustness_class_details.csv
    robustness_overall_metrics.csv
    robustness_class_stability.csv
    robustness_lead_sensitivity.csv
    robustness_noise_sensitivity.csv
"""

from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.cardioai.data.ptbxl_loader import PTBXLDataset
from src.cardioai.evaluation.robustness import (
    load_model_bundle,
    run_robustness_test,
)


# Start with 100 records to validate runtime and output.
# Change to None to evaluate every eligible record in fold 10.
MAX_TEST_RECORDS = None

SAMPLING_RATE = 500
TEST_FOLD = 10
NOISE_LEVELS = (0.25, 0.5, 1.0, 2.0, 3.0)
RANDOM_SEED = 42

OUTPUT_DIR = PROJECT_ROOT / "artifacts" / "robustness"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    start_time = time.time()

    print("\nCARDIOAI DATASET-LEVEL ROBUSTNESS EVALUATION")
    print("=" * 55)

    print("\nLoading PTB-XL metadata...")
    dataset = PTBXLDataset(sampling_rate=SAMPLING_RATE)
    metadata = dataset.get_metadata().reset_index(drop=True)

    required_columns = {"strat_fold", "ecg_id"}
    missing_columns = required_columns.difference(metadata.columns)
    if missing_columns:
        raise ValueError(
            "PTB-XL metadata is missing required columns: "
            + ", ".join(sorted(missing_columns))
        )

    # Select official held-out test records only.
    test_metadata = metadata[
        pd.to_numeric(metadata["strat_fold"], errors="coerce")
        == TEST_FOLD
    ].copy()

    if test_metadata.empty:
        raise RuntimeError(
            f"No records were found in official fold {TEST_FOLD}."
        )

    if MAX_TEST_RECORDS is not None:
        test_metadata = test_metadata.head(int(MAX_TEST_RECORDS))

    print(f"Official test fold: {TEST_FOLD}")
    print(f"Records selected for this run: {len(test_metadata)}")
    print(f"Noise levels: {NOISE_LEVELS}")
    print("Loading trained baseline model...")

    model_bundle = load_model_bundle()
    classes = list(model_bundle["classes"])
    thresholds = np.asarray(
        model_bundle["thresholds"], dtype=float
    ).reshape(-1)

    if len(classes) != len(thresholds):
        raise ValueError(
            "Saved model classes and thresholds do not match."
        )

    all_summary = []
    all_details = []
    failed_records = []

    total = len(test_metadata)

    for completed, (metadata_index, row) in enumerate(
        test_metadata.iterrows(), start=1
    ):
        record_id = int(row["ecg_id"])

        try:
            record = dataset.get_record(index=int(metadata_index))
            signal = np.asarray(record["signal"], dtype=float)

            baseline, summary_df, details_df = run_robustness_test(
                signal=signal,
                model_bundle=model_bundle,
                noise_levels=NOISE_LEVELS,
                random_state=RANDOM_SEED,
            )

            summary_df.insert(0, "Record ID", record_id)
            details_df.insert(0, "Record ID", record_id)

            all_summary.append(summary_df)
            all_details.append(details_df)

        except Exception as exc:
            failed_records.append({
                "Record ID": record_id,
                "Metadata index": int(metadata_index),
                "Error": str(exc),
            })

        if completed == 1 or completed % 10 == 0 or completed == total:
            print(
                f"Processed {completed}/{total} records "
                f"({len(all_summary)} successful, "
                f"{len(failed_records)} failed)"
            )

    if not all_summary:
        raise RuntimeError(
            "No records were evaluated successfully. "
            "Check the error messages and model/data paths."
        )

    summary = pd.concat(all_summary, ignore_index=True)
    details = pd.concat(all_details, ignore_index=True)

    # Convert score thresholds into class-wise binary decisions.
    threshold_map = dict(zip(classes, thresholds))
    details["Threshold"] = details["Class"].map(threshold_map)
    details["Original selected"] = (
        details["Original score"] >= details["Threshold"]
    )
    details["Modified selected"] = (
        details["Modified score"] >= details["Threshold"]
    )
    details["Class decision changed"] = (
        details["Original selected"] != details["Modified selected"]
    )

    # Overall perturbation-level metrics.
    overall = (
        summary.groupby("Scenario", as_index=False)
        .agg(
            Perturbation_tests=("Changed prediction", "size"),
            Changed_predictions=("Changed prediction", "sum"),
            Mean_absolute_score_change=(
                "Mean absolute score change", "mean"
            ),
        )
    )
    overall["Prediction_stability_percent"] = (
        1.0
        - overall["Changed_predictions"] / overall["Perturbation_tests"]
    ) * 100.0

    # Class-wise decision stability.
    class_stability = (
        details.groupby("Class", as_index=False)
        .agg(
            Class_decision_tests=("Class decision changed", "size"),
            Changed_class_decisions=("Class decision changed", "sum"),
            Mean_absolute_score_change=(
                "Absolute score change", "mean"
            ),
        )
    )
    class_stability["Class_decision_stability_percent"] = (
        1.0
        - class_stability["Changed_class_decisions"]
        / class_stability["Class_decision_tests"]
    ) * 100.0

    # Sensitivity by lead, combining missing and noisy scenarios.
    lead_sensitivity = (
        summary.groupby(["Scenario", "Lead"], as_index=False)
        .agg(
            Tests=("Changed prediction", "size"),
            Changed_predictions=("Changed prediction", "sum"),
            Mean_absolute_score_change=(
                "Mean absolute score change", "mean"
            ),
        )
    )
    lead_sensitivity["Prediction_stability_percent"] = (
        1.0
        - lead_sensitivity["Changed_predictions"]
        / lead_sensitivity["Tests"]
    ) * 100.0

    # Noise-only trend, grouped by noise level.
    noise_rows = summary[
        summary["Scenario"].str.startswith("Noise x")
    ].copy()
    noise_rows["Noise level"] = (
        noise_rows["Scenario"]
        .str.replace("Noise x", "", regex=False)
        .astype(float)
    )
    noise_sensitivity = (
        noise_rows.groupby("Noise level", as_index=False)
        .agg(
            Tests=("Changed prediction", "size"),
            Changed_predictions=("Changed prediction", "sum"),
            Mean_absolute_score_change=(
                "Mean absolute score change", "mean"
            ),
        )
        .sort_values("Noise level")
    )
    noise_sensitivity["Prediction_stability_percent"] = (
        1.0
        - noise_sensitivity["Changed_predictions"]
        / noise_sensitivity["Tests"]
    ) * 100.0

    # Save machine-readable results.
    summary.to_csv(
        OUTPUT_DIR / "robustness_record_summary.csv", index=False
    )
    details.to_csv(
        OUTPUT_DIR / "robustness_class_details.csv", index=False
    )
    overall.to_csv(
        OUTPUT_DIR / "robustness_overall_metrics.csv", index=False
    )
    class_stability.to_csv(
        OUTPUT_DIR / "robustness_class_stability.csv", index=False
    )
    lead_sensitivity.to_csv(
        OUTPUT_DIR / "robustness_lead_sensitivity.csv", index=False
    )
    noise_sensitivity.to_csv(
        OUTPUT_DIR / "robustness_noise_sensitivity.csv", index=False
    )

    if failed_records:
        pd.DataFrame(failed_records).to_csv(
            OUTPUT_DIR / "robustness_failed_records.csv", index=False
        )

    # Report overall results.
    total_tests = len(summary)
    changed = int(summary["Changed prediction"].sum())
    stability = (1.0 - changed / total_tests) * 100.0

    print("\nEVALUATION COMPLETE")
    print("=" * 55)
    print(f"Successful ECG records: {len(all_summary)}")
    print(f"Failed ECG records: {len(failed_records)}")
    print(f"Perturbation tests: {total_tests}")
    print(f"Changed predictions: {changed}")
    print(f"Overall prediction stability: {stability:.2f}%")

    print("\nResults by scenario:")
    print(overall.to_string(index=False))

    print("\nClass-wise decision stability:")
    print(class_stability.to_string(index=False))

    print(f"\nCSV files saved in:\n{OUTPUT_DIR}")
    print(f"Elapsed time: {(time.time() - start_time) / 60:.1f} minutes")


if __name__ == "__main__":
    main()
