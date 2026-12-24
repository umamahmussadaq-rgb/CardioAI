# CardioAI: Product Report

**Course:** AI-853 — Advanced Programming in Python  
**Project track:** Track B — Product Development  
**Product:** CardioAI  
**Repository:** https://github.com/umamahmussadaq-rgb/CardioAI

> **Draft for completion.** This report documents the implemented prototype and published experiment records. User testing with five real participants has not yet been documented; therefore the user-evaluation findings and final usability conclusions remain pending. Do not submit this as a completed report until those sections are updated with real evidence.

## 1. Executive summary

CardioAI is a Python-based, Streamlit research and educational prototype for retrospective analysis of 12-lead ECG recordings from the PTB-XL dataset. It brings together waveform visualization, heuristic per-lead signal-quality screening, multi-label baseline classification, coefficient-based lead contribution summaries and controlled robustness experiments.

The motivation is that ECG classification outputs can be difficult to interpret when some input leads are noisy or unavailable. CardioAI therefore presents model outputs alongside per-lead quality indicators and experiments that examine how selected predictions change when one lead is removed or corrupted with synthetic Gaussian noise.

The current system is not a medical device, is not clinically validated and must not be used for diagnosis or treatment decisions.

## 2. Problem, target users and value

### Problem

Students and researchers working with multi-lead ECG datasets need to inspect waveforms, understand model outputs and explore how signal degradation affects predictions. A classifier output alone does not show which leads may be unreliable or how stable a decision is under controlled input perturbations.

### Intended users

The current target users are:
- Biomedical and electrical engineering students learning ECG signal processing and machine learning.
- Academic researchers exploring PTB-XL recordings and baseline classification workflows.
- Learners who need a visual demonstration of missing-lead and noisy-lead robustness experiments.

The current prototype is designed for educational and research use, not clinical workflows.

### Value proposition

CardioAI offers one interface for examining PTB-XL ECG records, viewing heuristic lead-quality indicators, inspecting five-class model scores, reviewing coefficient-based lead contributions and running controlled robustness experiments. It also documents the limitations of these outputs to reduce the risk of overinterpreting model scores.

## 3. Existing solutions and product gap

Publicly documented related tools include BRAVEHEART, Cardiolund ECG Parser and ECG-Kit. BRAVEHEART is an open-source MATLAB research package for ECG/VCG processing and measurements. Cardiolund ECG Parser provides automated rhythm analysis and categorization for integration into other systems. ECG-Kit is a MATLAB toolbox containing ECG processing algorithms and classifiers.

CardioAI is not claimed to outperform these tools. Its narrower educational focus is the integration of a Python/Streamlit PTB-XL workflow with a baseline multi-label classifier, transparent heuristic lead-quality indicators, coefficient-based lead contribution summaries and missing/noisy-lead stability experiments.

A feature-level desk comparison and source links are available in [COMPETITOR_ANALYSIS.md](COMPETITOR_ANALYSIS.md).

## 4. Product design and implementation

### Architecture

The architecture is documented in [ARCHITECTURE.md](ARCHITECTURE.md). In summary, PTB-XL metadata and waveforms are read by the dataset loader, then the Streamlit application exposes five analysis modules:

1. **ECG Analysis:** record selection and 12-lead waveform visualization.
2. **Signal Quality:** heuristic per-lead signal-quality indicators.
3. **Arrhythmia Classification:** baseline multi-label scores for NORM, MI, STTC, CD and HYP.
4. **Explainability:** relative lead contributions derived from model coefficients and engineered features.
5. **Robustness Testing:** single-lead removal and Gaussian-noise experiments compared with the original prediction.

### Technical method

The documented baseline extracts 11 statistical features from each of the 12 leads, resulting in 132 features per ECG. A StandardScaler and One-vs-Rest Logistic Regression pipeline produces scores for five PTB-XL diagnostic superclasses. Class thresholds are selected using the validation fold. The documented patient-independent split uses folds 1–8 for training, fold 9 for validation and fold 10 for testing.

The explainability display is a coefficient-based attribution proxy. It is not learned attention, a causal explanation or proof of clinical lead importance.

## 5. Results from implemented experiments

### Baseline classification

The repository's saved baseline evaluation reports 2,158 labelled test recordings and a macro F1-score of 0.6140 across NORM, MI, STTC, CD and HYP. These figures are reproduced here from the project's saved evaluation documentation and should be checked against the current artifact before final submission.

### Dataset-level robustness

The repository documents a fold-10 experiment over 2,198 ECG records. Each record was tested under 12 single-lead removal scenarios and 60 single-lead Gaussian-noise scenarios (12 leads × five noise levels), giving 72 perturbation scenarios per ECG and 158,256 tests in total. The reported run had zero failed records.

| Perturbation | Tests | Changed predictions | Stability |
|---|---:|---:|---:|
| Missing one lead | 26,376 | 12,358 | 53.15% |
| Gaussian noise × 0.25 | 26,376 | 1,569 | 94.05% |
| Gaussian noise × 0.5 | 26,376 | 3,774 | 85.69% |
| Gaussian noise × 1 | 26,376 | 7,540 | 71.41% |
| Gaussian noise × 2 | 26,376 | 11,987 | 54.55% |
| Gaussian noise × 3 | 26,376 | 13,934 | 47.17% |

Prediction stability means the proportion of perturbation cases where the threshold-selected class-label set remained the same as the unmodified ECG prediction. It is not classification accuracy; a stable prediction can still be incorrect. Synthetic zero replacement and Gaussian noise do not reproduce all real ECG acquisition artifacts.

Detailed tables are in [ROBUSTNESS_RESULTS.md](ROBUSTNESS_RESULTS.md) and the CSV files under the repository's `artifacts/robustness/` directory.

## 6. User testing and evaluation

**Status: pending real-world testing.** The capstone guideline requires testing with at least five real users and measured results. No participant results are claimed in this draft.

The planned protocol and blank participant evidence table are in [USER_TESTING_PLAN.md](USER_TESTING_PLAN.md). After five sessions, replace this section with:
- Number and broad categories of participants.
- Task completion and independent completion rates.
- Usability ratings, if collected consistently.
- Actual feedback themes and limitations.
- Changes made to the application based on feedback.

Do not fabricate participant identities, comments, ratings or task outcomes.

## 7. Business model hypothesis

The initial product is a free educational/research prototype. A plausible future model, subject to user discovery and legal/technical review, would be:
- **Primary users:** university courses, student research groups and academic labs.
- **Value offered:** reproducible ECG dataset exploration and teaching demonstrations.
- **Potential sustainability:** institutional support, sponsored research/teaching deployments or optional paid support/customization for academic groups.
- **Not proposed:** clinical diagnosis, treatment recommendations or sale as a medical device.

Willingness to pay has not been validated. This is a business-model hypothesis, not evidence of demand or revenue.

## 8. Limitations and next steps

Current limitations:
- The signal-quality indicators are heuristic and lack clinical validation.
- The baseline is classical machine learning, not a deep-learning attention model.
- Lead contribution values are coefficient-based and do not establish causality.
- Robustness tests currently use single-lead zero replacement and Gaussian noise.
- Synthetic corruption does not cover all real-world artifacts.
- External-dataset validation and clinical validation have not been performed.
- User testing with five participants remains outstanding.

Next steps:
1. Conduct and document five genuine user sessions.
2. Improve the interface based on observed usability issues.
3. Add more realistic artifact simulations and multi-lead corruption experiments.
4. Evaluate on an appropriate external dataset while accounting for differences in lead configuration and labels.
5. Add automated tests and reproducibility checks.
6. Revisit model architecture only if time and evidence justify it.

## 9. Conclusion

CardioAI currently provides a working educational workflow for PTB-XL waveform inspection, baseline multi-label classification, heuristic lead-quality screening, coefficient-based lead contribution summaries and controlled missing/noisy-lead robustness analysis. The published robustness experiment indicates that prediction stability decreases as perturbation severity increases, while the interpretation remains limited to the tested model and synthetic perturbations.

The prototype is a foundation for further research and teaching. Its value to intended users must still be assessed through the required five-person user evaluation. It is not clinically validated and must not be used for patient care.

## 10. Acknowledgement of LLM assistance

ChatGPT was used to assist with coding, documentation structure and editing. The project owner is responsible for understanding the implementation, verifying all results and conducting any user evaluation reported in the final submission.
