# FP-Agent Reproduction Audit

**Audit date:** 2026-11-30  
**Reference paper:** Ethan Wang, Zubair Shafiq, and Yash Vekaria, *FP-Agent: Fingerprinting AI Browsing Agents*, arXiv:2605.01247v1 (submitted 2026-05-02).  
**Author implementation:** https://github.com/ethanbwang/fp-agent  
**Dataset reference in paper and repository:** https://osf.io/j6b5p/

## Scope and evidence inspected

This is a source-code and artifact-availability audit, not a reproduction. The public GitHub repository exposes three main components:

- `honey_website/`: instrumented website and server.
- `data_collection/`: automation for running browsing-agent tasks and collecting requests.
- `classifier_training/`: preprocessing, feature extraction, classifier training, and evaluation.

The classifier-training README describes raw trial data as JSON grouped by agent, with browser-fingerprint requests, behavioral requests, and source metadata (website version, class label, task name, trial index, start/end times). It points to the OSF project for the raw data. The README also documents processed feature-vector data and a training pipeline.

The classifier implementation inspected uses XGBoost multi-class classification. Its training pipeline loads a pre-defined train/validation/test split, constructs feature vectors for browser, behavioral, or combined feature types, fits an XGBoost classifier, and reports accuracy, macro precision/recall/F1 and per-class metrics. The repository also contains separate holdout-agent and holdout-task experiment scripts. The holdout-agent script evaluates combinations of unseen agent classes and reports open-set metrics including AUROC, unseen-class AUPRC, unseen recall/precision, known-class accuracy, and false-reject rate under a configured budget. The task-holdout script rotates the held-out task among Shopping, Flight-booking, and Forums.

## Important reproduction distinction

The paper's reported results are prior-work results. They must not be presented as results from this project. A reproduction requires running the authors' pipeline against the authors' data and preserving the original feature definitions, class mapping, split files, hyperparameters, and evaluation protocol.

The repository README links to the OSF dataset, but the OSF project page and API endpoint could not be inspected from this environment (the page returned access errors). Therefore dataset file presence, file sizes, checksums, and downloadability have **not** yet been verified. Do not claim that the dataset has been downloaded or that the baseline has been reproduced.

## Compatibility gap with this project's collector

The current project collector records coarse key event categories and pointer/scroll events. The FP-Agent pipeline consumes a richer behavioral event stream and separately handles browser-fingerprint data. In particular, this project's present schema does not support the full FP-Agent feature vector or a faithful reproduction of its typing feature extraction. A direct comparison between the current Logistic Regression/Random Forest baseline and FP-Agent's XGBoost results would therefore be methodologically invalid.

## Reproduction checklist

- [ ] Verify OSF project access and enumerate every raw data file.
- [ ] Download the raw data from the authors' OSF project; record file names, sizes, and SHA-256 checksums.
- [ ] Record the exact Git commit of the authors' repository used for reproduction.
- [ ] Inspect and preserve the authors' split files and class mappings.
- [ ] Trace behavioral feature extraction from raw request bodies through the feature-index definitions.
- [ ] Run the authors' documented preprocessing and classifier scripts without changing the protocol.
- [ ] Capture environment versions, commands, random seeds, logs, and generated outputs.
- [ ] Compare reproduced metrics with the paper's tables/figures and document any discrepancies.
- [ ] Keep any new D0-D4 experiments separate from the prior-work reproduction.

## Research integrity constraints

- No synthetic observations or fabricated metrics.
- No claim of a successful reproduction until the authors' raw data and pipeline have actually been run.
- No new participant collection until institutional ethics approval, participant information, consent, retention, and security controls are in place.
- Any deviations from the authors' code or protocol must be disclosed and labelled as adaptations, not exact reproduction.
