"""
CardioAI - Streamlit application
Software-only ECG analysis using the PTB-XL dataset.

Run this command from the CardioAI project root:
    .\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
"""

from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# ---------------------------------------------------------------------
# Page configuration must be the first Streamlit command.
# ---------------------------------------------------------------------
st.set_page_config(
    page_title="CardioAI",
    page_icon="C",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------
# Project paths and imports
# ---------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DATASET_ROOT = PROJECT_ROOT / "data" / "ptb-xl"
MODEL_FILE = PROJECT_ROOT / "artifacts" / "cardioai_baseline.joblib"

LEAD_NAMES = [
    "I", "II", "III", "aVR", "aVL", "aVF",
    "V1", "V2", "V3", "V4", "V5", "V6",
]

try:
    from src.cardioai.data.ptbxl_loader import PTBXLDataset
    from src.cardioai.models.baseline import extract_ecg_features
    from src.cardioai.evaluation.robustness import (
        run_robustness_test,
        load_model_bundle,
    )
    IMPORT_ERROR = None
except Exception as exc:
    PTBXLDataset = None
    extract_ecg_features = None
    run_robustness_test = None
    load_model_bundle = None
    IMPORT_ERROR = exc


# ---------------------------------------------------------------------
# Cached resources
# ---------------------------------------------------------------------
@st.cache_resource(show_spinner="Loading PTB-XL dataset...")
def get_dataset():
    return PTBXLDataset(sampling_rate=500)


@st.cache_resource(show_spinner="Loading trained CardioAI model...")
def get_model_bundle():
    return load_model_bundle(MODEL_FILE)


def get_record_count(dataset):
    count = dataset.get_record_count()
    return int(count)


def load_record(dataset, record_index):
    record = dataset.get_record(index=int(record_index))

    if not isinstance(record, dict) or "signal" not in record:
        raise ValueError(
            "PTBXLDataset.get_record() must return a dictionary "
            "containing a 'signal' field."
        )

    signal = np.asarray(record["signal"], dtype=float)

    if signal.ndim != 2:
        raise ValueError(
            f"Record signal must be 2D; received {signal.shape}."
        )

    if signal.shape[1] != 12 and signal.shape[0] == 12:
        signal = signal.T

    if signal.shape[1] != 12:
        raise ValueError(
            f"Expected 12 leads; received signal shape {signal.shape}."
        )

    if not np.isfinite(signal).all():
        raise ValueError("The selected ECG contains non-finite values.")

    return record, signal


def get_record_labels(record):
    labels = record.get("labels", [])
    if labels is None:
        return []
    if isinstance(labels, str):
        return [labels]
    try:
        return list(labels)
    except TypeError:
        return [str(labels)]


def assess_signal_quality(signal):
    """
    Transparent screening indicators calculated per lead.
    This is a heuristic signal-quality screen, not a validated SQI model.
    """
    rows = []

    for i, lead_name in enumerate(LEAD_NAMES):
        x = np.asarray(signal[:, i], dtype=float)
        std = float(np.std(x))
        amplitude = float(np.max(x) - np.min(x))
        finite = bool(np.isfinite(x).all())

        if not finite or std < 1e-8 or amplitude < 1e-7:
            status = "Review"
            reason = "Flat, near-zero, or invalid signal"
            score = 0
        else:
            # Heuristic checks only; no clinical interpretation.
            clipped_fraction = float(
                np.mean(np.abs(x) >= np.percentile(np.abs(x), 99.9))
            )
            if std > 0.0 and amplitude > 0.0:
                score = 100
                status = "Moderate"
                reason = "Basic amplitude checks passed"
            else:
                score = 0
                status = "Review"
                reason = "Insufficient signal variation"

        rows.append({
            "Lead": lead_name,
            "Quality indicator": score,
            "Status": status,
            "Reason": reason,
            "Standard deviation": std,
            "Peak-to-peak amplitude": amplitude,
        })

    return pd.DataFrame(rows)


def make_ecg_figure(signal, sampling_rate, title="12-lead ECG"):
    sampling_rate = float(sampling_rate or 500)
    time_axis = np.arange(signal.shape[0]) / sampling_rate

    fig = make_subplots(
        rows=6,
        cols=2,
        subplot_titles=LEAD_NAMES,
        vertical_spacing=0.07,
        horizontal_spacing=0.08,
    )

    for i, lead_name in enumerate(LEAD_NAMES):
        row = i // 2 + 1
        col = i % 2 + 1
        fig.add_trace(
            go.Scatter(
                x=time_axis,
                y=signal[:, i],
                mode="lines",
                name=lead_name,
                line={"width": 1},
                showlegend=False,
            ),
            row=row,
            col=col,
        )
        fig.update_xaxes(title_text="Time (s)", row=row, col=col)

    fig.update_layout(
        title=title,
        height=1050,
        margin={"l": 30, "r": 20, "t": 65, "b": 30},
    )
    return fig


def classify_signal(signal, bundle):
    features = np.asarray(
        extract_ecg_features(signal), dtype=float
    ).reshape(1, -1)

    model = bundle["model"]
    classes = list(bundle["classes"])
    thresholds = np.asarray(bundle["thresholds"], dtype=float).reshape(-1)

    scores = np.asarray(model.predict_proba(features)[0], dtype=float)

    if len(scores) != len(classes) or len(scores) != len(thresholds):
        raise ValueError(
            "Model scores, classes, and thresholds have different lengths."
        )

    predictions = [
        classes[i] for i, score in enumerate(scores)
        if score >= thresholds[i]
    ]

    result = pd.DataFrame({
        "Class": classes,
        "Model score": scores,
        "Decision threshold": thresholds,
        "Selected": [
            "Yes" if scores[i] >= thresholds[i] else "No"
            for i in range(len(classes))
        ],
    })

    return predictions, result


def calculate_lead_contributions(signal, bundle):
    """
    Approximate lead-wise contribution using absolute logistic-regression
    coefficient magnitudes grouped by the 11 features per lead.

    This is a coefficient-based global/local proxy, not attention or
    causal attribution.
    """
    model = bundle["model"]
    features = np.asarray(
        extract_ecg_features(signal), dtype=float
    ).reshape(1, -1)

    estimator = model
    if hasattr(model, "estimators_"):
        estimators = [
            est for est in model.estimators_
            if hasattr(est, "coef_")
        ]
        if not estimators:
            raise ValueError("No coefficient-based estimators found.")
        coefficients = np.vstack([
            np.asarray(est.coef_).reshape(-1)
            for est in estimators
        ])
        coefficient_strength = np.mean(np.abs(coefficients), axis=0)
    elif hasattr(estimator, "coef_"):
        coefficient_strength = np.mean(
            np.abs(np.asarray(estimator.coef_)), axis=0
        )
    else:
        raise ValueError(
            "The saved model does not expose coefficients for this "
            "explainability method."
        )

    if len(coefficient_strength) != len(features[0]):
        raise ValueError(
            "Coefficient count does not match extracted feature count."
        )

    # 11 features are extracted per lead in the current baseline.
    features_per_lead = len(coefficient_strength) // 12
    if features_per_lead * 12 != len(coefficient_strength):
        raise ValueError(
            "Expected an equal number of features for each of 12 leads."
        )

    contribution = (
        np.abs(features[0]) * coefficient_strength
    ).reshape(12, features_per_lead).sum(axis=1)

    total = float(contribution.sum())
    percentages = (
        contribution / total * 100.0
        if total > 0 else np.zeros(12)
    )

    return pd.DataFrame({
        "Lead": LEAD_NAMES,
        "Contribution (%)": percentages,
    }).sort_values("Contribution (%)", ascending=False)


# ---------------------------------------------------------------------
# Main interface
# ---------------------------------------------------------------------
st.title("CardioAI")
st.caption(
    "Explainable and quality-aware ECG analysis using PTB-XL. "
    "Research and educational use only; not a clinical diagnostic system."
)

if IMPORT_ERROR is not None:
    st.error("CardioAI could not import one or more project modules.")
    st.exception(IMPORT_ERROR)
    st.stop()

if not DATASET_ROOT.exists():
    st.error(f"PTB-XL dataset folder was not found: {DATASET_ROOT}")
    st.info(
        "Expected location: CardioAI/data/ptb-xl. "
        "Check that the dataset folder is in the project directory."
    )
    st.stop()

if not MODEL_FILE.exists():
    st.warning(
        "The trained model file was not found. "
        "ECG viewing and quality screening can still be used, but "
        "classification, explainability, and robustness require "
        "artifacts/cardioai_baseline.joblib."
    )

with st.sidebar:
    st.header("CardioAI Controls")

    try:
        dataset = get_dataset()
        total_records = get_record_count(dataset)
    except Exception as exc:
        st.error("Unable to initialize the PTB-XL dataset.")
        st.exception(exc)
        st.stop()

    st.write(f"Available PTB-XL records: **{total_records:,}**")
    record_index = st.number_input(
        "Record index",
        min_value=0,
        max_value=max(0, total_records - 1),
        value=0,
        step=1,
    )

    page = st.radio(
        "Module",
        [
            "ECG Analysis",
            "Signal Quality",
            "Arrhythmia Classification",
            "Explainability",
            "Robustness Testing",
        ],
    )

try:
    record, signal = load_record(dataset, record_index)
except Exception as exc:
    st.error("Unable to load the selected ECG record.")
    st.exception(exc)
    st.stop()

sampling_rate = record.get("sampling_rate", 500)
record_id = record.get("record_id", f"Record {record_index}")
reference_labels = get_record_labels(record)

st.subheader(f"Selected ECG: {record_id}")
meta_col1, meta_col2, meta_col3 = st.columns(3)
meta_col1.metric("Record index", f"{int(record_index)}")
meta_col2.metric("Sampling rate", f"{sampling_rate} Hz")
meta_col3.metric("Signal duration", f"{signal.shape[0] / float(sampling_rate):.1f} s")

if page == "ECG Analysis":
    st.subheader("12-lead ECG waveform")
    st.plotly_chart(
        make_ecg_figure(signal, sampling_rate),
        use_container_width=True,
    )
    st.markdown("**Reference dataset labels**")
    st.write(", ".join(map(str, reference_labels)) if reference_labels else "No labels available.")

elif page == "Signal Quality":
    st.subheader("Per-lead signal screening")
    st.caption(
        "These are simple amplitude/variation checks. They are not a "
        "validated clinical signal-quality index."
    )
    quality_df = assess_signal_quality(signal)
    q1, q2, q3 = st.columns(3)
    q1.metric("Good", int((quality_df["Status"] == "Good").sum()))
    q2.metric("Moderate", int((quality_df["Status"] == "Moderate").sum()))
    q3.metric("Review", int((quality_df["Status"] == "Review").sum()))
    st.dataframe(quality_df, use_container_width=True, hide_index=True)
    st.plotly_chart(
        go.Figure(
            go.Bar(
                x=quality_df["Lead"],
                y=quality_df["Standard deviation"],
                name="Standard deviation",
            )
        ).update_layout(
            title="Signal variation by lead",
            xaxis_title="ECG lead",
            yaxis_title="Standard deviation",
        ),
        use_container_width=True,
    )

elif page == "Arrhythmia Classification":
    st.subheader("Baseline model classification")
    if not MODEL_FILE.exists():
        st.error("Train the baseline model first.")
    else:
        try:
            bundle = get_model_bundle()
            predictions, score_df = classify_signal(signal, bundle)
            st.markdown("**Model-selected superclass labels**")
            st.write(", ".join(predictions) if predictions else "No class crossed its decision threshold.")
            st.dataframe(score_df, use_container_width=True, hide_index=True)
            st.caption(
                "Scores are model outputs, not calibrated clinical probabilities "
                "or medical diagnoses."
            )
            st.markdown("**PTB-XL reference labels**")
            st.write(", ".join(map(str, reference_labels)) if reference_labels else "No labels available.")
        except Exception as exc:
            st.error("Classification could not be completed.")
            st.exception(exc)

elif page == "Explainability":
    st.subheader("Lead-wise coefficient contribution")
    if not MODEL_FILE.exists():
        st.error("Train the baseline model first.")
    else:
        try:
            bundle = get_model_bundle()
            importance_df = calculate_lead_contributions(signal, bundle)
            st.dataframe(importance_df, use_container_width=True, hide_index=True)
            st.plotly_chart(
                go.Figure(
                    go.Bar(
                        x=importance_df["Lead"],
                        y=importance_df["Contribution (%)"],
                    )
                ).update_layout(
                    title="Relative lead contribution",
                    xaxis_title="ECG lead",
                    yaxis_title="Contribution (%)",
                ),
                use_container_width=True,
            )
            st.caption(
                "This is a coefficient-based feature contribution proxy. "
                "It is not a causal explanation or a learned attention map."
            )
        except Exception as exc:
            st.error("Explainability could not be calculated.")
            st.exception(exc)

elif page == "Robustness Testing":
    st.subheader("Missing-lead and noisy-lead experiments")
    st.write(
        "The test modifies one lead at a time and compares model scores "
        "against the original ECG prediction."
    )

    if not MODEL_FILE.exists():
        st.error("Train the baseline model before running robustness tests.")
    else:
        noise_levels = st.multiselect(
            "Gaussian noise levels (multiples of lead standard deviation)",
            options=[0.25, 0.5, 1.0, 2.0, 3.0],
            default=[0.5, 1.0, 2.0],
        )

        run_test = st.button(
            "Run robustness evaluation",
            type="primary",
            disabled=(len(noise_levels) == 0),
        )

        if run_test:
            try:
                bundle = get_model_bundle()
                with st.spinner("Running missing-lead and noise experiments..."):
                    baseline, summary_df, details_df = run_robustness_test(
                        signal=signal,
                        model_bundle=bundle,
                        noise_levels=tuple(noise_levels),
                    )

                st.markdown("**Original ECG prediction**")
                st.write(baseline["Original predicted classes"])
                baseline_scores = pd.DataFrame(
                    [
                        {"Class": key, "Original score": value}
                        for key, value in baseline["Original scores"].items()
                    ]
                )
                st.dataframe(
                    baseline_scores,
                    use_container_width=True,
                    hide_index=True,
                )

                changed_count = int(summary_df["Changed prediction"].sum())
                total_count = len(summary_df)
                c1, c2, c3 = st.columns(3)
                c1.metric("Perturbation tests", total_count)
                c2.metric("Changed predictions", changed_count)
                c3.metric(
                    "Prediction stability",
                    f"{(1 - changed_count / total_count) * 100:.1f}%"
                    if total_count else "N/A",
                )

                st.markdown("**Experiment summary**")
                st.dataframe(
                    summary_df.sort_values(
                        "Mean absolute score change",
                        ascending=False,
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

                st.plotly_chart(
                    go.Figure(
                        go.Bar(
                            x=summary_df["Lead"],
                            y=summary_df["Mean absolute score change"],
                            color=summary_df["Scenario"],
                            barmode="group",
                        )
                    ).update_layout(
                        title="Mean absolute score change by perturbation",
                        xaxis_title="Lead",
                        yaxis_title="Mean absolute score change",
                    ),
                    use_container_width=True,
                )

                st.markdown("**Class-wise score changes**")
                st.dataframe(
                    details_df,
                    use_container_width=True,
                    hide_index=True,
                )

                st.download_button(
                    "Download robustness summary (CSV)",
                    data=summary_df.to_csv(index=False).encode("utf-8"),
                    file_name=f"cardioai_robustness_record_{record_index}.csv",
                    mime="text/csv",
                )
                st.download_button(
                    "Download detailed score changes (CSV)",
                    data=details_df.to_csv(index=False).encode("utf-8"),
                    file_name=f"cardioai_robustness_details_record_{record_index}.csv",
                    mime="text/csv",
                )
            except Exception as exc:
                st.error("Robustness evaluation failed.")
                st.exception(exc)

st.divider()
st.caption(
    "CardioAI is a research prototype. Outputs must not be used "
    "for diagnosis, treatment, or clinical decision-making."
)
