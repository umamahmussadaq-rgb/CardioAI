# Competitor Analysis and Product Positioning

**Project:** CardioAI  
**Track:** B — Product Development  
**Purpose:** Desk research for the capstone product report. This is a feature-level comparison based on public product descriptions, not hands-on testing or a claim that CardioAI is clinically superior.

## Comparison

| Existing solution | Main purpose and capabilities | Difference from current CardioAI scope |
|---|---|---|
| [BRAVEHEART](https://www.sciencedirect.com/science/article/pii/S0169260723004649) | Open-source MATLAB software for research ECG/VCG processing, filtering, fiducial annotation, measurements and graphical/numeric outputs. | CardioAI is a Python/Streamlit educational workflow focused on PTB-XL, five-superclass ML classification, per-lead heuristic quality indicators and controlled missing/noisy-lead prediction-stability experiments. |
| [Cardiolund ECG Parser](https://cardiolund.com/ecg-parser/) | Commercial ECG parsing software for 1–12 lead signals, beat/rhythm categorization, interval measurements and machine-readable output for integration. | CardioAI is an openly documented student research prototype rather than a commercial ECG parser or clinical decision-support component. |
| [ECG-Kit](https://physionet.org/content/ecgkit/1.0/) | MATLAB toolbox combining ECG processing algorithms, QRS detectors, delineation and heartbeat classifiers, with support for multiple ECG formats. | CardioAI provides an integrated Streamlit interface and reports model prediction stability under simulated lead dropout and Gaussian noise, using the PTB-XL dataset. |

## Positioning and differentiation

CardioAI's current differentiating emphasis is the combination of:
1. A browser-based Streamlit interface for inspecting PTB-XL 12-lead recordings.
2. Transparent, heuristic per-lead signal-quality screening.
3. A reproducible multi-label baseline classifier for NORM, MI, STTC, CD and HYP.
4. Coefficient-based lead contribution summaries.
5. Controlled single-lead removal and Gaussian-noise experiments, with prediction stability reported separately from classification accuracy.

These are scope distinctions, not proof of market novelty. A broader literature and product review would be needed before making a novelty or superiority claim.

## Current limitations relative to established solutions

- CardioAI has not undergone clinical validation or regulatory assessment.
- Its signal-quality indicators are heuristics, not a clinically validated SQI.
- Its explainability display is coefficient-based and is not a learned attention mechanism or causal explanation.
- Its current perturbation tests use synthetic zero replacement and Gaussian noise; these do not represent every real acquisition artifact.
- The baseline is a classical machine-learning model, not a deep neural network.

## Product gap and intended users

The intended educational/research users are biomedical engineering students, ECG signal-processing learners and researchers experimenting with PTB-XL. CardioAI aims to make a compact workflow for visualization, baseline classification, lead contribution inspection and controlled robustness analysis accessible in one interface.

**Evidence still required:** interview at least five potential users and record their actual needs, feedback and observed task outcomes in [USER_TESTING_PLAN.md](USER_TESTING_PLAN.md). Do not treat this desk review as user validation.

## Sources

- Stabenau and Waks, *BRAVEHEART: Open-source software for automated electrocardiographic and vectorcardiographic analysis*, Computer Methods and Programs in Biomedicine (2023): https://doi.org/10.1016/j.cmpb.2023.107798
- Cardiolund ECG Parser product description: https://cardiolund.com/ecg-parser/
- PhysioNet ECG-Kit software record: https://physionet.org/content/ecgkit/1.0/
