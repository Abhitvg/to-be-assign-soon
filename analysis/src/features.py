import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = {
    "session_id", "participant_code", "label", "task_id",
    "event_type", "elapsed_ms", "payload"
}
ALLOWED_EVENT_TYPES = {"key_down", "key_up", "pointer", "scroll", "task"}
ALLOWED_PAYLOAD_KEYS = {
    "key_class", "action", "value", "x", "y", "delta", "pointer_type"
}


def _payload(value: Any) -> dict:
    if isinstance(value, dict):
        parsed = value
    elif value is None or (isinstance(value, float) and np.isnan(value)) or value == "":
        parsed = {}
    else:
        parsed = json.loads(value)
    if not isinstance(parsed, dict):
        raise ValueError("payload must be a JSON object")
    unexpected = set(parsed) - ALLOWED_PAYLOAD_KEYS
    if unexpected:
        raise ValueError("payload contains prohibited or unsupported fields")
    if any(isinstance(item, (dict, list)) for item in parsed.values()):
        raise ValueError("payload values must be scalar")
    return parsed


def load_events(path: str | Path) -> pd.DataFrame:
    frame = pd.read_csv(path)
    missing = REQUIRED_COLUMNS - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    extra = set(frame.columns) - REQUIRED_COLUMNS
    if extra:
        raise ValueError(f"Unsupported input columns: {sorted(extra)}")
    if frame.empty:
        raise ValueError("Input dataset is empty")
    if frame[list(REQUIRED_COLUMNS - {"payload"})].isna().any().any():
        raise ValueError("Required event fields contain null values")
    if not set(frame["event_type"]).issubset(ALLOWED_EVENT_TYPES):
        raise ValueError("Input contains unsupported event types")
    frame["elapsed_ms"] = pd.to_numeric(frame["elapsed_ms"], errors="raise")
    if not np.isfinite(frame["elapsed_ms"]).all() or (frame["elapsed_ms"] < 0).any():
        raise ValueError("elapsed_ms must be finite and non-negative")
    frame["payload_obj"] = frame["payload"].map(_payload)
    for column in ("participant_code", "label", "task_id"):
        if frame.groupby("session_id")[column].nunique().max() != 1:
            raise ValueError(f"A session_id maps to multiple {column} values")
    return frame.sort_values(["session_id", "elapsed_ms"], kind="stable")


def _safe_stats(values: list[float], prefix: str) -> dict[str, float]:
    if not values:
        return {f"{prefix}_{name}": 0.0 for name in ("mean", "std", "median", "p90")}
    arr = np.asarray(values, dtype=float)
    return {
        f"{prefix}_mean": float(np.mean(arr)),
        f"{prefix}_std": float(np.std(arr)),
        f"{prefix}_median": float(np.median(arr)),
        f"{prefix}_p90": float(np.percentile(arr, 90)),
    }


def extract_session_features(events: pd.DataFrame) -> pd.DataFrame:
    events = events.copy()
    if "payload_obj" not in events.columns:
        events["payload_obj"] = events["payload"].map(_payload)
    rows = []
    for session_id, group in events.groupby("session_id", sort=True):
        group = group.sort_values("elapsed_ms", kind="stable")
        first = group.iloc[0]
        downs, ups = [], []
        pointer_points, scroll_deltas = [], []
        for row in group.itertuples(index=False):
            payload = row.payload_obj
            if row.event_type == "key_down":
                downs.append(float(row.elapsed_ms))
            elif row.event_type == "key_up":
                ups.append(float(row.elapsed_ms))
            elif row.event_type == "pointer" and "x" in payload and "y" in payload:
                pointer_points.append((float(payload["x"]), float(payload["y"])))
            elif row.event_type == "scroll" and "delta" in payload:
                scroll_deltas.append(float(payload["delta"]))

        dwell, flight = [], []
        pending_downs = []
        all_times = group[["event_type", "elapsed_ms"]].itertuples(index=False, name=None)
        previous_up = None
        for event_type, timestamp in all_times:
            timestamp = float(timestamp)
            if event_type == "key_down":
                if previous_up is not None:
                    flight.append(timestamp - previous_up)
                pending_downs.append(timestamp)
            elif event_type == "key_up" and pending_downs:
                down_time = pending_downs.pop(0)
                if timestamp >= down_time:
                    dwell.append(timestamp - down_time)
                previous_up = timestamp

        pointer_distances = [
            float(np.hypot(b[0] - a[0], b[1] - a[1]))
            for a, b in zip(pointer_points, pointer_points[1:])
        ]
        duration = max(0.0, float(group["elapsed_ms"].max() - group["elapsed_ms"].min()))
        row_out = {
            "session_id": session_id,
            "participant_code": first.participant_code,
            "label": first.label,
            "task_id": first.task_id,
            "duration_ms": duration,
            "key_down_count": len(downs),
            "key_up_count": len(ups),
            "key_down_rate_per_min": (len(downs) / duration * 60000) if duration > 0 else 0.0,
            "pointer_count": len(pointer_points),
            "pointer_path_length": float(sum(pointer_distances)),
            "scroll_count": len(scroll_deltas),
            "scroll_abs_total": float(sum(abs(x) for x in scroll_deltas)),
        }
        row_out.update(_safe_stats(dwell, "dwell_ms"))
        row_out.update(_safe_stats(flight, "flight_ms"))
        rows.append(row_out)
    result = pd.DataFrame(rows)
    if result["session_id"].duplicated().any():
        raise ValueError("Each session_id must map to exactly one feature row")
    if result.groupby("session_id")["participant_code"].nunique().max() != 1:
        raise ValueError("A session_id maps to multiple participant codes")
    if result.groupby("session_id")["label"].nunique().max() != 1:
        raise ValueError("A session_id maps to multiple labels")
    return result
