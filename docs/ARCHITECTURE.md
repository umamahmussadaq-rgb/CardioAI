# CardioAI Software Architecture

CardioAI is a retrospective, software-only research and educational prototype. It processes previously recorded PTB-XL ECGs; it does not acquire live patient signals.

## Architecture diagram

```mermaid
flowchart TD
    A[PTB-XL dataset on local machine] --> B[PTB-XL metadata and waveform loader]
    B --> C[12-lead ECG record]
    C --> D[Streamlit application]
    D --> E[ECG visualization]
    D --> F[Per-lead heuristic signal quality]
    D --> G[Baseline classification]
    D --> H[Coefficient-based lead contribution]
    D --> I[Single-lead robustness tests]
    G --> J[Saved model bundle]
    K[Training and evaluation pipeline] --> J
    I --> L[Prediction stability summaries]
    H --> M[Lead contribution table/visualization]
    F --> N[Quality indicator summary]
    E --> O[User-facing research interface]
    M --> O
    N --> O
    L --> O
```

## Component responsibilities

| Component | Repository location | Responsibility |
|---|---|---|
| User interface | `app/streamlit_app.py` | Record selection and the five interactive analysis modules. |
| Dataset loading | `src/cardioai/data/` | Read PTB-XL metadata and waveform records. |
| Signal quality | `src/cardioai/preprocessing/` | Calculate heuristic signal-quality indicators. |
| Baseline model | `src/cardioai/models/` | Extract per-lead features and run the saved multi-label classifier. |
| Explainability | `src/cardioai/explainability/` | Summarize coefficient-based feature/lead contributions. |
| Robustness evaluation | `src/cardioai/evaluation/` | Test single-lead removal and Gaussian-noise perturbations. |
| Batch experiment | `run_batch_robustness.py` | Run dataset-level fold-10 robustness experiments and save CSV outputs. |
| Model artifacts | `artifacts/` | Store the trained model, baseline metrics and robustness outputs. |

## Data flow

1. PTB-XL is downloaded separately by the user and kept outside version control.
2. The loader reads the metadata and corresponding 12-lead waveform.
3. The selected ECG is passed to the relevant analysis module.
4. The baseline model extracts 11 statistical features per lead (132 features per ECG), scales them and produces five class scores.
5. The explainability module derives relative lead contribution summaries from model coefficients and engineered features.
6. The robustness module modifies one lead at a time, reruns inference and compares threshold-selected class decisions with the original prediction.
7. The Streamlit interface displays plots, tables and stability summaries.

## Reproducibility and safety

- The baseline uses the official patient-independent PTB-XL folds documented in the README.
- The saved model and thresholds are required for inference.
- Robustness prediction stability is not classification accuracy.
- Model scores are not calibrated clinical probabilities.
- Quality flags are heuristic indicators, not clinical quality labels.
- No clinical validation has been performed. The software must not be used for diagnosis or treatment decisions.
