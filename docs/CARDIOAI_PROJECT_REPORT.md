# CardioAI Project Report

**Project title:** CardioAI: An Explainable and Quality-Aware AI-Based ECG Analysis and Arrhythmia Classification System  
**Course:** AI-853 — Advanced Programming in Python  
**Project track:** Track B — Product Development  
**Repository:** https://github.com/umamahmussadaq-rgb/CardioAI  
**Application:** Streamlit  
**Dataset:** PTB-XL (12-lead ECG)

> **Scope and safety statement:** CardioAI is a retrospective research and educational software prototype. It is not clinically validated, is not a medical device, and must not be used for diagnosis, treatment, or clinical decision-making.

---

## 1. Executive summary

CardioAI is a Python-based application for exploring 12-lead electrocardiogram (ECG) recordings from the PTB-XL dataset. It combines ECG waveform visualization, heuristic signal-quality screening at the lead level, a baseline multi-label classifier, coefficient-based lead-contribution summaries, and controlled robustness experiments.

The project addresses a practical learning and research problem: classification results alone do not show how individual ECG leads contribute to a model's output or how predictions respond when a lead is unavailable or corrupted. CardioAI presents these aspects in a single Streamlit interface and documents the limits of each analysis.

The implemented baseline extracts statistical features from each lead and uses a StandardScaler with One-vs-Rest Logistic Regression to estimate five PTB-XL diagnostic superclasses: NORM, MI, STTC, CD, and HYP. The robustness workflow applies one-lead-at-a-time zero replacement and Gaussian noise, then compares the resulting threshold-selected labels with the original prediction.

The reported baseline macro F1-score is 0.6140 on 2,158 labelled fold-10 records. A separate dataset-level robustness experiment covers 2,198 fold-10 ECGs and 158,256 perturbation scenarios. These are technical research results, not evidence of clinical effectiveness.

## 2. Problem statement and objectives

### 2.1 Problem

Students and researchers working with multi-lead ECG data need to inspect signal morphology, explore machine-learning outputs, and understand how signal degradation can affect predictions. A classifier's output on its own does not indicate whether one or more input leads may be unreliable, nor does it show how sensitive the output is to missing or noisy signals.

### 2.2 Project objectives

The project was developed to:

1. Load and visualize previously recorded 12-lead ECG signals.
2. Provide transparent, per-lead signal-quality indicators.
3. Apply a reproducible baseline classifier to five diagnostic superclasses.
4. Summarize lead contributions using model coefficients and engineered features.
5. Test prediction stability under controlled missing-lead and noisy-lead conditions.
6. Present the workflow through an accessible Streamlit interface.

The current project is software-only. It does not acquire live ECG signals, interface with physical electrodes, or monitor patients in real time.

## 3. Intended users and value proposition

The intended users are biomedical and electrical engineering students, ECG signal-processing learners, and academic researchers exploring PTB-XL data and baseline machine-learning workflows.

CardioAI brings several educational tasks together: waveform inspection, lead-level screening, classification-score review, coefficient-based contribution analysis, and robustness experimentation. Its value is as an integrated, inspectable teaching and research prototype rather than a clinical diagnostic product.

## 4. Dataset and methodology

### 4.1 Dataset

The project uses the publicly available PTB-XL 12-lead ECG dataset. The application and baseline workflow use signals sampled at 500 Hz. Raw dataset files are not included in the GitHub repository; users must obtain PTB-XL from PhysioNet and follow its access, citation, and usage requirements.

Dataset source: https://physionet.org/content/ptb-xl/

### 4.2 Preprocessing and feature extraction

Each ECG contains 12 leads: I, II, III, aVR, aVL, aVF, V1, V2, V3, V4, V5, and V6. The baseline extracts 11 statistical features from each lead, producing 132 features per recording. The features summarize distribution and amplitude characteristics, including mean, standard deviation, extrema, root-mean-square amplitude, peak-to-peak range, median, quartiles, skewness, and kurtosis.

### 4.3 Classification model

The baseline uses a StandardScaler followed by a One-vs-Rest Logistic Regression classifier. It produces scores for five diagnostic superclasses:

- **NORM** — normal ECG superclass
- **MI** — myocardial infarction
- **STTC** — ST/T change
- **CD** — conduction disturbance
- **HYP** — hypertrophy

Class-specific decision thresholds are selected using the validation partition. The documented patient-independent PTB-XL split uses folds 1–8 for training, fold 9 for validation, and fold 10 for testing.

The scores are model outputs and are not calibrated clinical probabilities.

## 5. Application modules

The Streamlit application provides five modules:

1. **ECG Analysis:** selects a PTB-XL recording and displays its 12-lead waveforms, sampling information, and available reference labels.
2. **Signal Quality:** displays lead-wise indicators and basic signal statistics. These indicators are heuristic screening measures, not a clinically validated signal-quality index.
3. **Arrhythmia Classification:** runs the saved baseline model and displays scores, class-specific thresholds, and selected superclass labels.
4. **Explainability:** presents relative lead contributions derived from model coefficients and engineered features. This is a coefficient-based attribution proxy; it is not a learned attention map, causal explanation, or proof of clinical lead importance.
5. **Robustness Testing:** removes or corrupts one lead at a time and compares the modified prediction with the original result.

## 6. Software architecture and implementation

The project is organized into an application layer, dataset-loading utilities, preprocessing and quality assessment, model and feature extraction, explainability, evaluation, and saved artifacts.

The Streamlit application is located at `app/streamlit_app.py`. Supporting code is under `src/cardioai/`, while the saved baseline model and evaluation outputs are stored under `artifacts/`. The dataset loader reads the PTB-XL metadata and waveform files from a local dataset directory. The model bundle is used by the classification, explainability, and robustness modules.

The architecture and data-flow diagram are documented separately in [ARCHITECTURE.md](ARCHITECTURE.md). Installation instructions and repository structure are available in the [README](../README.md).

## 7. Experimental results

### 7.1 Baseline classification

The saved baseline evaluation reports the following result:

| Evaluation item | Result |
|---|---:|
| Labelled fold-10 recordings | 2,158 |
| Diagnostic superclasses | 5 |
| Macro F1-score | **0.6140** |

The labelled-record count is specific to the baseline classification evaluation. Records without mapped diagnostic superclass labels are excluded from this metric calculation.

### 7.2 Robustness experiment design

A separate robustness evaluation used all 2,198 ECG recordings in PTB-XL fold 10. Each ECG was evaluated under 72 perturbation scenarios:

- 12 missing-lead scenarios, where one lead at a time was replaced with zeros.
- 60 Gaussian-noise scenarios, consisting of 12 leads tested at five noise levels: 0.25, 0.5, 1, 2, and 3 times the original standard deviation of the selected lead.

This produced 158,256 perturbation scenarios. The reported run recorded zero failed records.

### 7.3 Overall prediction stability

| Perturbation | Tests | Changed predictions | Stability |
|---|---:|---:|---:|
| Missing one lead | 26,376 | 12,358 | 53.15% |
| Gaussian noise × 0.25 | 26,376 | 1,569 | 94.05% |
| Gaussian noise × 0.5 | 26,376 | 3,774 | 85.69% |
| Gaussian noise × 1 | 26,376 | 7,540 | 71.41% |
| Gaussian noise × 2 | 26,376 | 11,987 | 54.55% |
| Gaussian noise × 3 | 26,376 | 13,934 | 47.17% |

Prediction stability is the proportion of perturbation cases in which the threshold-selected set of labels remained unchanged compared with the original ECG prediction. It is not classification accuracy: a prediction may remain stable and still be incorrect.

### 7.4 Interpretation

For this model and the defined synthetic perturbations, prediction stability generally decreased as Gaussian-noise intensity increased. Removing a lead also caused substantial changes in some cases. In the reported missing-lead experiment, aVR removal produced the lowest stability (10.33%), while V6 removal produced the highest (85.85%). Under Gaussian noise ×3, leads I, II, and III had the lowest lead-specific stability (6.23%, 7.32%, and 6.96%, respectively).

These results describe sensitivity of this particular baseline model to the specified input modifications. They do not establish clinical lead importance or diagnostic performance. Full tables are available in [ROBUSTNESS_RESULTS.md](ROBUSTNESS_RESULTS.md) and the CSV outputs in the repository's `artifacts/robustness/` directory.

## 8. Existing solutions and product positioning

Publicly documented related tools include BRAVEHEART, Cardiolund ECG Parser, and ECG-Kit. BRAVEHEART is an open-source MATLAB research package for ECG/VCG processing and measurements. Cardiolund ECG Parser provides ECG parsing and rhythm categorization capabilities. ECG-Kit is a MATLAB toolbox containing ECG processing algorithms and classifiers.

CardioAI does not claim to outperform these tools. Its narrower educational focus is the integration of PTB-XL visualization, a five-superclass Python baseline, heuristic per-lead quality screening, coefficient-based lead-contribution summaries, and missing/noisy-lead prediction-stability experiments in one Streamlit interface. The detailed feature-level desk comparison is in [COMPETITOR_ANALYSIS.md](COMPETITOR_ANALYSIS.md).

## 9. Business model hypothesis

The current prototype is intended to be freely accessible for educational and research use. Potential future users include university courses, student research groups, and academic laboratories. Possible sustainability approaches could include institutional support, sponsored teaching or research deployments, and optional customization or support for academic groups.

This is a preliminary business-model hypothesis only. Willingness to pay, demand, and revenue have not been validated. The project is not proposed as a clinical diagnostic service or medical device.

## 10. Limitations, risks, and future work

### 10.1 Current limitations

- The signal-quality indicators are heuristic and have not been clinically validated.
- The baseline uses engineered statistical features and classical machine learning; it is not a deep-learning model.
- Lead-contribution values are coefficient-based and do not establish causality.
- Robustness experiments modify one lead at a time using zero replacement or Gaussian noise.
- These synthetic perturbations do not reproduce all real acquisition artifacts, such as baseline wander, muscle noise, electrode motion, or simultaneous multi-lead degradation.
- External-dataset validation and clinical validation have not been performed.
- Model scores are not calibrated clinical probabilities.

### 10.2 Future work

1. Add more realistic ECG artifact simulations and simultaneous multi-lead corruption.
2. Evaluate the model on an appropriate external dataset, accounting for differences in labels and lead configuration.
3. Add automated tests and reproducibility checks for the data loader, model pipeline, and application modules.
4. Investigate quality-aware modelling and compare the baseline with stronger time-series approaches.
5. Improve the interface and documentation through further technical review.
6. Conduct any future usability evaluation only with an appropriate study design and genuine collected feedback.

## 11. Conclusion

CardioAI provides an integrated educational workflow for PTB-XL ECG visualization, heuristic lead-quality screening, five-class baseline classification, coefficient-based lead-contribution summaries, and controlled robustness analysis. The baseline evaluation reports a macro F1-score of 0.6140 on 2,158 labelled test records. The separate robustness experiment shows that prediction stability can decline as the severity of synthetic lead corruption increases.

The project demonstrates how ECG signal inspection, classical machine learning, model-output interpretation, and robustness testing can be combined in a Python application. Its findings are limited to the dataset, model, and experiments described here. Further technical evaluation and external validation are required before drawing broader conclusions.

## 12. Acknowledgement and responsibility

ChatGPT was used to assist with coding support, documentation organization, and editing. The project owner is responsible for understanding the implementation, verifying the reported results against the saved artifacts, and ensuring that the final academic submission complies with course requirements.

---

## References

1. Wagner, P. et al. PTB-XL, a large publicly available electrocardiography dataset. PhysioNet: https://physionet.org/content/ptb-xl/
2. BRAVEHEART: Open-source software for automated electrocardiographic and vectorcardiographic analysis. https://doi.org/10.1016/j.cmpb.2023.107798
3. Cardiolund ECG Parser. https://cardiolund.com/ecg-parser/
4. PhysioNet ECG-Kit. https://physionet.org/content/ecgkit/1.0/
5. CardioAI project repository and implementation: https://github.com/umamahmussadaq-rgb/CardioAI
