import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, confusion_matrix,
    f1_score, precision_score, recall_score, roc_auc_score, roc_curve
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

META = {"session_id", "participant_code", "label", "task_id"}

def evaluate(features: pd.DataFrame, output_dir: str | Path, test_size: float = 0.25, random_state: int = 42) -> dict:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    if features["label"].nunique() != 2:
        raise ValueError("Binary baseline requires exactly two documented labels")
    if features["participant_code"].nunique() < 4:
        raise ValueError("At least four distinct participants are required for a grouped holdout")
    X = features.drop(columns=[c for c in META if c in features.columns])
    X = X.replace([np.inf, -np.inf], np.nan).fillna(0)
    y = features["label"].astype(str)
    groups = features["participant_code"].astype(str)

    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
    train_idx, test_idx = next(splitter.split(X, y, groups))
    if y.iloc[train_idx].nunique() != 2 or y.iloc[test_idx].nunique() != 2:
        raise ValueError("Grouped split does not contain both labels in train and test; collect a suitable dataset or predefine a valid grouped split.")

    estimators = {
        "logistic_regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced", random_state=random_state)),
        "random_forest": RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=random_state, min_samples_leaf=2),
    }
    results = {
        "dataset": {
            "sessions": int(len(features)),
            "participants": int(groups.nunique()),
            "labels": sorted(y.unique().tolist()),
            "split": "GroupShuffleSplit by participant_code",
            "random_state": random_state,
            "test_size": test_size,
        },
        "models": {}
    }
    for name, model in estimators.items():
        model.fit(X.iloc[train_idx], y.iloc[train_idx])
        pred = model.predict(X.iloc[test_idx])
        classes = list(model.classes_)
        positive_label = classes[1]
        score = model.predict_proba(X.iloc[test_idx])[:, classes.index(positive_label)]
        truth_binary = (y.iloc[test_idx] == positive_label).astype(int)
        fpr, tpr, thresholds = roc_curve(truth_binary, score)
        auc = roc_auc_score(truth_binary, score)
        youden = tpr - fpr
        best = int(np.argmax(youden))
        results["models"][name] = {
            "positive_label": positive_label,
            "accuracy": float(accuracy_score(y.iloc[test_idx], pred)),
            "balanced_accuracy": float(balanced_accuracy_score(y.iloc[test_idx], pred)),
            "precision": float(precision_score(y.iloc[test_idx], pred, pos_label=positive_label, zero_division=0)),
            "recall": float(recall_score(y.iloc[test_idx], pred, pos_label=positive_label, zero_division=0)),
            "f1": float(f1_score(y.iloc[test_idx], pred, pos_label=positive_label, zero_division=0)),
            "roc_auc": float(auc),
            "youden_threshold": float(thresholds[best]),
            "confusion_matrix_labels": classes,
            "confusion_matrix": confusion_matrix(y.iloc[test_idx], pred, labels=classes).tolist(),
            "test_participants": sorted(groups.iloc[test_idx].unique().tolist()),
        }
        pd.DataFrame({"fpr": fpr, "tpr": tpr, "threshold": thresholds}).to_csv(output / f"{name}_roc.csv", index=False)
    with (output / "metrics.json").open("w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)
    return results
