# CardioAI

**CardioAI** is a software-only research and educational platform for 12-lead ECG analysis using the PTB-XL dataset. The current implementation combines ECG visualization, heuristic per-lead signal-quality screening, a multi-label baseline classifier, coefficient-based lead contribution analysis, and robustness experiments involving missing and noisy leads.

> **Research prototype only.** CardioAI is not clinically validated and must not be used for diagnosis, treatment, or clinical decision-making.

## Project objectives

- Load and inspect previously recorded 12-lead ECGs from PTB-XL.
- Visualize ECG waveforms and metadata.
- Screen individual leads using transparent signal-quality indicators.
- Classify five PTB-XL diagnostic superclasses with a multi-label baseline model.
- Provide a coefficient-based lead contribution view.
- Measure prediction stability under simulated missing-lead and Gaussian-noise perturbations.

The active workflow is software-only. It does not currently perform live ECG acquisition, physical electrode acquisition, or real-time patient monitoring.

## Implemented application modules

The Streamlit application provides five modules:

1. **ECG Analysis** — select a PTB-XL record and visualize its 12 ECG leads.
2. **Signal Quality** — inspect per-lead heuristic quality indicators. These indicators are screening heuristics, not a clinically validated signal-quality index.
3. **Arrhythmia Classification** — run the saved baseline model and display scores for NORM, MI, STTC, CD, and HYP.
4. **Explainability** — display relative lead contributions derived from the baseline model's coefficients and engineered features. This is a coefficient-based attribution proxy, not a causal explanation or learned attention mechanism.
5. **Robustness Testing** — compare the original prediction with single-lead removal and single-lead Gaussian-noise experiments for a selected ECG.

## Dataset and methodology

- **Dataset:** PTB-XL, a publicly available 12-lead ECG dataset. Obtain it from the official [PTB-XL dataset page](https://physionet.org/content/ptb-xl/).
- **Sampling rate used by the application and baseline:** 500 Hz.
- **Input:** 12 leads — I, II, III, aVR, aVL, aVF, V1, V2, V3, V4, V5, V6.
- **Classification task:** multi-label prediction of five diagnostic superclasses: NORM, MI, STTC, CD, HYP.
- **Feature extraction:** 11 statistical features per lead (132 features per ECG).
- **Baseline model:** StandardScaler followed by One-vs-Rest Logistic Regression.
- **Thresholds:** selected per class using the validation fold.
- **Patient-independent official PTB-XL split:** folds 1–8 for training, fold 9 for validation, and fold 10 for testing.

Raw PTB-XL data is not included in this repository. Download it separately and place the extracted dataset under `data/ptb-xl/` so that the metadata file and waveform folders are available to the loader.

## Baseline classification result

The saved baseline evaluation reports:

| Metric | Result |
|---|---:|
| Test recordings used for baseline classification | 2,158 |
| Macro F1-score | **0.6140** |
| Classes | NORM, MI, STTC, CD, HYP |

The baseline training pipeline excludes recordings without mapped diagnostic superclass labels. The 2,158-record figure therefore refers to labelled examples used for the baseline test metrics.

The saved model bundle is `artifacts/cardioai_baseline.joblib`; the corresponding metrics and thresholds are in `artifacts/baseline_results.json`.

## Dataset-level robustness evaluation

A separate robustness script evaluated all **2,198 ECG records** present in PTB-XL fold 10. This experiment measures prediction stability under perturbations; it is not an accuracy evaluation.

For each ECG, the script ran 72 scenarios:

- 12 single-lead removal scenarios (the selected lead was replaced with zeros).
- 60 single-lead Gaussian-noise scenarios (12 leads × five noise levels).
- Noise standard deviations were 0.25, 0.5, 1, 2, and 3 times the original standard deviation of the perturbed lead.

This produced **158,256 perturbation scenarios** (2,198 × 72), with no failed records in the reported run.

### Overall prediction stability

Prediction stability is the percentage of perturbation scenarios for which the threshold-selected set of class labels remained the same as the original ECG prediction.

| Perturbation | Tests | Changed predictions | Stability |
|---|---:|---:|---:|
| Missing one lead | 26,376 | 12,358 | 53.15% |
| Gaussian noise × 0.25 | 26,376 | 1,569 | 94.05% |
| Gaussian noise × 0.5 | 26,376 | 3,774 | 85.69% |
| Gaussian noise × 1 | 26,376 | 7,540 | 71.41% |
| Gaussian noise × 2 | 26,376 | 11,987 | 54.55% |
| Gaussian noise × 3 | 26,376 | 13,934 | 47.17% |

### Lead and class observations

- In the missing-lead experiment, aVR removal had the lowest prediction stability (**10.33%**); V6 removal had the highest (**85.85%**).
- At Gaussian noise ×3, leads I, II, and III had the lowest stability (**6.23%**, **7.32%**, and **6.96%**, respectively).
- Across all perturbation conditions, class-decision stability was CD **92.27%**, HYP **91.42%**, MI **89.95%**, STTC **87.49%**, and NORM **86.62%**.
- These findings describe sensitivity of this particular model under the defined synthetic perturbations. They do not establish the clinical importance of a lead.

Detailed results are available in [artifacts/robustness/](artifacts/robustness/) and summarized in [docs/ROBUSTNESS_RESULTS.md](docs/ROBUSTNESS_RESULTS.md).

## Repository structure

```text
CardioAI/
├── app/
│   └── streamlit_app.py
├── artifacts/
│   ├── cardioai_baseline.joblib
│   ├── baseline_results.json
│   └── robustness/
│       ├── robustness_overall_metrics.csv
│       ├── robustness_lead_sensitivity.csv
│       ├── robustness_class_stability.csv
│       └── additional robustness CSV outputs
├── data/
│   └── ptb-xl/                 # downloaded locally; excluded from Git
├── docs/
│   └── ROBUSTNESS_RESULTS.md
├── src/
│   └── cardioai/
│       ├── data/
│       ├── preprocessing/
│       ├── models/
│       ├── explainability/
│       └── evaluation/
├── run_batch_robustness.py
├── requirements.txt
├── PROPOSAL.md
└── README.md
```

## Setup and execution

### 1. Clone the repository

```bash
git clone https://github.com/umamahmussadaq-rgb/CardioAI.git
cd CardioAI
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Download PTB-XL

Download PTB-XL from PhysioNet, follow its access and citation requirements, extract it, and place the dataset in:

```text
CardioAI/data/ptb-xl/
```

The loader expects the PTB-XL metadata and waveform files in that directory.

### 5. Run the Streamlit application

From the repository root:

```powershell
python -m streamlit run app/streamlit_app.py
```

The saved model artifact must be present at `artifacts/cardioai_baseline.joblib` for classification, explainability, and robustness functions.

### 6. Re-run dataset-level robustness evaluation

From the repository root:

```powershell
python run_batch_robustness.py
```

The script is configured for a 100-record pilot by default. Set `MAX_TEST_RECORDS = None` in the script to process the complete fold 10. Outputs are written to `artifacts/robustness/`.

## Reproducibility and interpretation

- The baseline model and thresholds are saved in the model bundle.
- The batch robustness script uses a fixed random seed for Gaussian noise generation.
- Robustness results depend on the saved model, feature extraction, dataset version, and perturbation settings.
- Prediction stability is not classification accuracy. A prediction can remain unchanged and still be incorrect.
- Model scores should not be interpreted as calibrated clinical probabilities.

## Limitations and future work

Current limitations:

- Signal-quality indicators are heuristic and are not clinically validated.
- Explainability is based on model coefficients and engineered features; it is not causal attribution.
- Robustness experiments replace or add noise to one lead at a time.
- Gaussian noise and zero replacement do not reproduce all real ECG acquisition artefacts.
- The current robustness experiment does not cover simultaneous multi-lead corruption, baseline wander, muscle artefacts, electrode motion, or external-dataset validation.
- No clinical validation has been performed.

Potential future work includes realistic ECG artefact simulation, simultaneous multi-lead corruption, external-dataset evaluation, improved quality-aware modelling, and comparison with stronger time-series models.

## Capstone documentation

- [Software architecture and data flow](docs/ARCHITECTURE.md)
- [Competitor analysis and product positioning](docs/COMPETITOR_ANALYSIS.md)
- [Track B product report draft](docs/PRODUCT_REPORT_DRAFT.md)
- [User-testing protocol and evidence sheet](docs/USER_TESTING_PLAN.md)
- [Final completion checklist](docs/NEXT_STEPS.md)

**User evaluation status:** The user-testing protocol is provided, but the five required real-user sessions have not yet been documented. No participant feedback or usability scores are claimed.

## Python skills profile

The course guideline requires one completed target and its link here:
- [ ] HackerRank: Python (Basic) and Problem Solving (Basic) certificates; or
- [ ] LeetCode: 30 Python problems, including 10 Medium; or
- [ ] Exercism: 25 free-track Python exercises; or
- [ ] Kaggle: 2 public notebooks with clear write-ups.

**Profile/certificate link:** Pending completion. Add the real link after reaching one target.

## Screenshots

Application screenshots can be added under `docs/images/` and embedded here once captured from the current running application. The repository documentation does not currently include image assets.

## Citation and intended use

Please cite the PTB-XL dataset according to its PhysioNet record and associated publication. Follow all dataset terms and licensing requirements.

CardioAI is intended for research and education only. It is not a medical device and must not be used for diagnosis or treatment decisions.
