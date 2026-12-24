# CardioAI User Testing Plan

**Status: Not yet completed.** This document is a protocol and blank evidence sheet. No participants, interviews, quotations, ratings or outcomes have been invented.

## Objective

Evaluate whether intended educational/research users can understand and use the CardioAI Streamlit prototype to inspect an ECG, review signal-quality indicators, obtain a baseline model output, inspect lead contributions and run a robustness experiment.

## Participants

Recruit at least five real potential users, ideally people who could plausibly use an educational ECG analysis tool (for example biomedical/electrical engineering students, research students or ECG signal-processing learners).

Obtain informed agreement before recording feedback. Do not collect patient data, medical records or unnecessary personal identifiers. Use participant codes P1–P5.

## Suggested 10–15 minute test

1. Explain that CardioAI is a research/educational prototype, not a diagnostic system.
2. Ask the participant to select a PTB-XL record and locate the 12-lead waveform.
3. Ask them to find the per-lead quality summary and explain what a flagged lead means.
4. Ask them to run or inspect the five-class baseline output.
5. Ask them to locate the lead contribution summary and explain its limitations.
6. Ask them to run a missing-lead or noisy-lead robustness test and explain prediction stability.
7. Ask them to rate usability and identify confusing or missing features.

Do not coach participants through a task unless they become stuck; record whether each task was completed independently.

## Questions

- What was easiest to understand?
- Which screen or result was confusing?
- Did the five modules fit your expected workflow?
- Did the quality indicators help you identify leads that may need review?
- Was the distinction between a model score and a clinical probability clear?
- Was the robustness stability result understandable?
- What one change would make the tool more useful for learning or research?

## Participant evidence sheet

Complete one row per actual participant after the session. Use anonymous participant codes.

| Participant code | User category (non-identifying) | ECG view task | Quality task | Classification task | Explainability task | Robustness task | Main feedback / suggested improvement |
|---|---|---|---|---|---|---|---|
| P1 | Pending | Pending | Pending | Pending | Pending | Pending | Pending |
| P2 | Pending | Pending | Pending | Pending | Pending | Pending | Pending |
| P3 | Pending | Pending | Pending | Pending | Pending | Pending | Pending |
| P4 | Pending | Pending | Pending | Pending | Pending | Pending | Pending |
| P5 | Pending | Pending | Pending | Pending | Pending | Pending | Pending |

## Metrics to calculate after testing

- Task completion rate = completed tasks / attempted tasks × 100.
- Independent completion rate = tasks completed without help / attempted tasks × 100.
- Average usability rating, if you use a consistent 1–5 scale.
- Number of participants who identified the research-only / non-clinical limitation correctly.
- Count and themes of improvement suggestions.

Report the denominator and missing responses. Do not claim statistical significance from five participants.

## Consent and privacy note

Tell participants that feedback is for a course project, participation is voluntary, and responses will be reported anonymously. Do not record names, contact details or sensitive health information in this repository.

## Evidence required before final report

- Date and approximate duration of each session.
- Participant code and broad user category.
- Actual task outcomes.
- Actual ratings and verbatim comments only if the participant explicitly agrees.
- Summary of changes made in response to feedback.

**This section must remain marked pending until the sessions have genuinely taken place.**
