# Reproducible analysis pipeline

This package converts **approved, labelled event exports** into session-level behavioural features and participant-grouped detector evaluations.

## Research integrity boundary

- The pipeline does not create participant observations.
- Do not label synthetic or test-fixture events as human or agent observations.
- Do not run on participant data until the study's ethics approval, consent, data-management plan and access controls permit the intended analysis.
- Labels must come from documented provenance (for example, controlled collection condition), not from model inference.
- The split is grouped by participant to prevent sessions from the same participant leaking across train and test sets.
- Metrics are descriptive of the supplied dataset and protocol; they do not establish generalisation beyond that sample.

## FP-Agent prior-work reproduction

See [FP-Agent reproduction audit](FP_AGENT_REPRODUCTION_AUDIT.md) for the inspected author repository structure, classifier/evaluation design, compatibility gaps, and the outstanding dataset-verification checklist. The authors' results are prior work; this repository has not yet reproduced them.

## Input

CSV with exactly one event per row and these columns:

`session_id,participant_code,label,task_id,event_type,elapsed_ms,payload`

`payload` is JSON. Supported payload fields are the event schema fields used by the collection API: `key_class`, `action`, `value`, `x`, `y`, `delta`, `pointer_type`. Unknown columns and payload fields are rejected. Never include typed text, key values, clipboard contents, passwords or free-form participant responses.

Required label values are supplied by the study's documented condition mapping. The tool does not assume which label is human or agent.

## Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.run --input path/to/approved_events.csv --output outputs/run-001
```

Outputs are written only from the supplied input: `session_features.csv`, `metrics.json`, and one ROC-coordinate CSV per model (`logistic_regression_roc.csv` and `random_forest_roc.csv`). The CLI refuses datasets with fewer than two labels or fewer than four distinct participants. It uses a participant-grouped holdout split.

## Current feature set

- Key down/up counts and rate
- Dwell-time summaries (key-down to matching key-up, in event order)
- Flight-time summaries (previous key-up to next key-down)
- Pointer event count and path length
- Scroll event count and absolute scroll distance

Because the browser intentionally records only broad key categories, this dataset cannot support per-character digraph/trigraph timing or text-conditioned language features. Those require a separately justified, approved instrumentation design; do not silently infer them from this schema.

## Interpretation

The initial estimators are logistic regression and random forest baselines. Results include ROC AUC, balanced accuracy, precision, recall, F1, confusion matrix and the estimator's default 0.5 decision threshold. No threshold tuning is performed on the test set. Confidence intervals, repeated grouped cross-validation, calibration and subgroup analysis are planned follow-ups; do not claim they exist in this version.
