# CardioAI Robustness Evaluation

## Experiment summary

| Item | Value |
|---|---:|
| Dataset | PTB-XL |
| Test partition | Official stratified fold 10 |
| ECG records evaluated | 2,198 |
| Leads | 12 |
| Perturbation scenarios per record | 72 |
| Total perturbation scenarios | 158,256 |
| Failed records in reported run | 0 |

The robustness script selects fold-10 metadata rows and evaluates each ECG signal using the saved baseline model. This is a prediction-stability experiment, not a test-set accuracy calculation.

## Perturbation protocol

### Missing lead

Each of the 12 leads is replaced with zeros separately. All other leads are left unchanged.

### Gaussian noise

Independent Gaussian noise is added to one lead at a time. Its standard deviation is a multiple of the original standard deviation of that lead: 0.25×, 0.5×, 1×, 2×, and 3×. There are 12 lead-specific experiments at each noise level.

## Overall results

| Scenario | Tests | Changed predictions | Mean absolute score change | Stability |
|---|---:|---:|---:|---:|
| Missing lead | 26,376 | 12,358 | 0.132185 | 53.15% |
| Noise ×0.25 | 26,376 | 1,569 | 0.011077 | 94.05% |
| Noise ×0.5 | 26,376 | 3,774 | 0.028055 | 85.69% |
| Noise ×1 | 26,376 | 7,540 | 0.066810 | 71.41% |
| Noise ×2 | 26,376 | 11,987 | 0.129905 | 54.55% |
| Noise ×3 | 26,376 | 13,934 | 0.178927 | 47.17% |

Prediction stability is calculated as 100 × (1 − changed predictions / perturbation tests). A prediction is considered changed when its threshold-selected set of superclass labels differs from the original prediction.

## Missing-lead sensitivity

| Removed lead | Stability |
|---|---:|
| aVR | 10.33% |
| I | 30.85% |
| II | 42.36% |
| III | 50.86% |
| aVL | 43.72% |
| aVF | 40.31% |
| V1 | 59.74% |
| V2 | 73.34% |
| V3 | 65.47% |
| V4 | 70.52% |
| V5 | 64.42% |
| V6 | 85.85% |

## Noise ×3 lead sensitivity

| Corrupted lead | Stability |
|---|---:|
| I | 6.23% |
| II | 7.32% |
| III | 6.96% |
| aVR | 32.26% |
| aVL | 41.17% |
| aVF | 45.59% |
| V1 | 57.10% |
| V2 | 77.57% |
| V3 | 64.51% |
| V4 | 77.25% |
| V5 | 69.06% |
| V6 | 81.03% |

## Class-wise decision stability

Each class has 158,256 class-level decisions across all perturbations.

| Class | Changed decisions | Mean absolute score change | Stability |
|---|---:|---:|---:|
| CD | 12,229 | 0.073130 | 92.27% |
| HYP | 13,579 | 0.093667 | 91.42% |
| MI | 15,900 | 0.076332 | 89.95% |
| NORM | 21,171 | 0.119404 | 86.62% |
| STTC | 19,803 | 0.093266 | 87.49% |

## Interpretation

Prediction stability decreases as Gaussian-noise intensity increases. Zero-replacement missing-lead experiments also cause substantial prediction changes; aVR removal produced the lowest stability in this run. Under noise ×3, limb leads I, II, and III produced the lowest stability.

These observations characterize the response of this baseline model to the specified perturbations. They do not establish clinical lead importance or diagnostic performance.

## Important limitations

1. The robustness script evaluates all 2,198 fold-10 ECG records. The baseline classification report uses 2,158 labelled test recordings because its training pipeline excludes records without mapped diagnostic superclass labels. These sample counts refer to different procedures and must not be conflated.
2. The experiment perturbs one lead at a time; simultaneous multi-lead corruption was not evaluated.
3. Gaussian noise and zero replacement are controlled synthetic perturbations, not a complete simulation of real-world ECG artefacts.
4. Prediction stability is not accuracy. Unchanged predictions may still be incorrect.
5. No external-dataset or clinical validation is reported.

## Related result files

- [Overall metrics](../artifacts/robustness/robustness_overall_metrics.csv)
- [Lead sensitivity](../artifacts/robustness/robustness_lead_sensitivity.csv)
- [Class stability](../artifacts/robustness/robustness_class_stability.csv)
- [Baseline metrics](../artifacts/baseline_results.json)
