# CardioAI Application Screenshots and Research Figures

This folder is intended to hold screenshots captured from the running Streamlit application.

## Recommended screenshots

Capture screenshots from the current application (using representative PTB-XL records, with no personal or patient-identifiable data):

1. `docs/images/ecg_analysis.png` — ECG Analysis page showing all 12 leads.
2. `docs/images/signal_quality.png` — Signal Quality page showing lead-wise indicators.
3. `docs/images/arrhythmia_classification.png` — Arrhythmia Classification page showing model scores and the research-only disclaimer.
4. `docs/images/explainability.png` — Explainability page showing lead contribution results.
5. `docs/images/robustness_testing.png` — Robustness Testing page showing original prediction and perturbation results.

## Research figures

The robustness visualizations generated from the fold-10 evaluation should be stored in `docs/images/`:

- `overall_stability.png`
- `lead_sensitivity_heatmap.png`
- `noise_sensitivity.png`
- `class_stability.png`

The full report should be stored at `docs/CardioAI_Robustness_Evaluation_Report.pdf`.

## Add screenshots to the repository

1. Run the Streamlit application locally.
2. Open each of the five modules and capture a clear screenshot.
3. Avoid including personal information or unrelated desktop content.
4. In GitHub, open the repository and choose **Add file → Upload files**.
5. Upload the screenshots into `docs/images/` and commit with a descriptive message, such as `Add CardioAI application screenshots`.

Only add screenshots that accurately represent the current version of the application.