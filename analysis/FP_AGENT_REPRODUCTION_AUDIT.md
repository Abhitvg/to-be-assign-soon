# FP-Agent Reproduction Audit

**Audit date:** 2026-11-30  
**Reference paper:** Ethan Wang, Zubair Shafiq, and Yash Vekaria, *FP-Agent: Fingerprinting AI Browsing Agents*, arXiv:2605.01247v1 (submitted 2026-05-02).  
**Author implementation:** https://github.com/ethanbwang/fp-agent  
**Dataset reference in paper and repository:** https://osf.io/j6b5p/  
**View-only URL supplied by the authors' repository:** https://osf.io/j6b5p/overview?view_only=ac4ad89fbde540269aaaa85a2249cad6

## Scope and evidence inspected

This is a source-code and artifact-availability audit, not a reproduction. The author repository exposes three main components:

- `honey_website/`: instrumented website and server.
- `data_collection/`: automation for running browsing-agent tasks and collecting requests.
- `classifier_training/`: preprocessing, feature extraction, classifier training, and evaluation.

The classifier-training README describes raw trial data as JSON grouped by agent, with browser-fingerprint requests, behavioral requests, and source metadata (website version, class label, task name, trial index, start/end times). It points to the OSF project for raw data and documents a processed feature-vector dataset.

The classifier implementation inspected uses XGBoost multiclass classification. Its training pipeline loads a pre-defined train/validation/test split, constructs browser, behavioral, or combined feature vectors, fits an XGBoost classifier, and reports accuracy, macro precision/recall/F1 and per-class metrics. Separate scripts evaluate holdout-agent and holdout-task experiments. The holdout-agent script evaluates combinations of unseen agent classes and reports AUROC, unseen-class AUPRC, unseen recall/precision, known-class accuracy, and false-reject rate under a configured budget. The task-holdout script rotates the held-out task among Shopping, Flight-booking, and Forums.

## Dataset availability verified through view-only page

The OSF project is marked **Private Project**, but the repository's view-only URL renders a page that lists three files in OSF Storage:

| File | Displayed size | Displayed last-modified time |
|---|---:|---|
| `raw_dataset.json` | 4.3 GB | Aug 27, 2026, 02:57 AM |
| `feature_vectors.json` | 15.8 MB | Aug 27, 2026, 08:07 PM |
| `train_test_split.npz` | 11.2 MB | May 8, 2026, 03:20 PM |

The page also displays a download-as-ZIP option. The OSF API endpoints tested without the view-only context returned HTTP 401, so the API listing cannot be treated as public unauthenticated access. The view-only browser interface was inspected directly. It exposes individual **Download** controls on file detail pages and a **Download As Zip** control on the project overview. An attempt to initiate the 15.8 MB feature-vector download through the remote browser timed out; the browser session subsequently expired. Therefore, the UI exposes an authorized download path, but **no completed transfer is confirmed**. No dataset file has been downloaded, hashed, or inspected locally.

The processed feature vectors and split file are much smaller than the raw dataset and are the sensible first artifacts to attempt to retrieve. Before using them, verify their schema, labels, feature dimensions, split membership, and relationship to the exact author-code revision. Do not assume the processed files are sufficient for every experiment or for auditing the raw preprocessing.

## Important reproduction distinction

The paper's reported results are prior-work results. They must not be presented as results from this project. A reproduction requires running the authors' pipeline against the authors' data and preserving the original feature definitions, class mapping, split files, hyperparameters, and evaluation protocol.

## Compatibility gap with this project's collector

The current project collector records coarse key event categories and pointer/scroll events. The FP-Agent pipeline consumes a richer behavioral event stream and separately handles browser-fingerprint data. This project's present schema does not support the full FP-Agent feature vector or a faithful reproduction of its typing feature extraction. A direct comparison between the current Logistic Regression/Random Forest results and FP-Agent's XGBoost results would therefore be methodologically invalid.

## Reproduction checklist

- [x] Locate the authors' repository and inspect its classifier/data-collection documentation and experiment scripts.
- [x] Pin the inspected author repository revision: `a9bdba8701ec0447e98462e95780ea3b0beefd6a` (`main`, commit dated 2026-08-28).
- [x] Inspect the authors' view-only OSF page and record listed filenames and displayed sizes.
- [ ] Retrieve `feature_vectors.json` and `train_test_split.npz` through the authorized view-only route.
- [ ] Verify file integrity and record SHA-256 checksums; retain original filenames and provenance.
- [ ] Inspect processed feature dimensions, class labels, split arrays, and sample counts.
- [ ] Retrieve `raw_dataset.json` only if needed and feasible; it is 4.3 GB, so plan storage and transfer before attempting it.
- [ ] Record the exact Git commit of the authors' repository used for reproduction.
- [ ] Trace behavioral feature extraction from raw request bodies through the feature-index definitions.
- [ ] Run the authors' documented preprocessing and classifier scripts without changing the protocol.
- [ ] Capture environment versions, commands, random seeds, logs, and generated outputs.
- [ ] Compare reproduced metrics with the paper's tables/figures and document any discrepancies.
- [ ] Keep any new D0-D4 experiments separate from the prior-work reproduction.

## Research integrity constraints

- No synthetic observations or fabricated metrics.
- No claim of a successful reproduction until the authors' data and pipeline have actually been run.
- No new participant collection until institutional ethics approval, participant information, consent, retention, and security controls are in place.
- Any deviations from the authors' code or protocol must be disclosed and labelled as adaptations, not exact reproduction.


## Expanded implementation audit (author revision pinned above)

The author's classifier-training README specifies Python **3.13** and **uv**. The source exposes the following data flow:

1. Raw JSON is grouped by agent/class label. Each trial contains `fpjs_data`, `behavioral_data`, and `source` metadata.
2. Behavioral request bodies are decoded and their `eventFrames` arrays are combined. The events are normalized through `preprocess_tuple` and passed to `BehavioralFV.parse_events`.
3. Browser fingerprint requests are parsed separately by `FingerprintFV`.
4. The processed dataset is serialized as a JSON object with top-level `data` and `label_mapping`. The `data` member maps class labels to source-keyed records containing `fpjs` and `behavioral` feature vectors.
5. The split archive is loaded by the author code with `numpy.load(..., allow_pickle=True)` and expects six arrays: `X_train`, `X_val`, `X_test`, `y_train`, `y_val`, and `y_test`.

The default split helper uses stratified `train_test_split` with `test_size=0.2` and `random_state=32`; validation defaults to zero. The classifier uses XGBoost with `multi:softmax`, `max_depth=6`, `learning_rate=0.1`, `n_estimators=150`, and `random_state=32` unless overridden. The task-holdout experiment trains on two tasks and tests on the third, rotating among Shopping, Flight-booking, and Forums. The holdout-agent experiment enumerates combinations of agent classes, excludes Human from the candidate held-out agent set, and reports open-set metrics with a default false-reject budget of 0.05.

### Security and reproducibility cautions

- The author's split loader explicitly enables NumPy pickle loading. **Do not inspect an untrusted `.npz` with `allow_pickle=True`**: NumPy object arrays can invoke pickle deserialization. First inspect the ZIP members and NPY headers without unpickling. Only consider the original loader after provenance and file integrity have been independently established, and preferably in an isolated environment.
- The raw data contains request headers and request bodies. Treat it as potentially sensitive; do not publish raw records or copy them into this repository.
- The author's pipeline imports PostgreSQL-backed processing code and expects `DATABASE_URL` even though preprocessed feature vectors may permit a separate training-only path. The actual runnable command path must be verified against the downloaded artifacts before claiming reproduction.
- The default stratified split is sample-level, not participant/agent-session-grouped. The author's distinct holdout-agent and holdout-task experiments answer different generalization questions; they must not be conflated with the project's participant-grouped baseline.
- The author README's processed-data example is abbreviated; the implementation's `AgentClassificationDataset.from_json` requires the top-level `data` and `label_mapping` fields. The actual artifact must be checked rather than inferred from the abbreviated example.

### Download attempt status (2026-11-30)

The OSF shared view-only page showed individual Download controls for the two smaller files. A remote-browser click attempt on `feature_vectors.json` timed out, and the browser session was destroyed. No transfer, local file, checksum, schema inspection, or training run resulted. Manual download/upload or a fresh authorized OSF browser session is still required.
