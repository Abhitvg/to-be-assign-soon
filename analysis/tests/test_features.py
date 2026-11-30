import json
import pandas as pd
import pytest

from src.features import extract_session_features, load_events

def frame():
    rows = []
    for participant in range(4):
        session = f"s{participant}"
        label = "condition_a" if participant < 2 else "condition_b"
        events = [
            ("key_down", 100, {"key_class": "character_or_control"}),
            ("key_up", 180, {"key_class": "character_or_control"}),
            ("key_down", 240, {"key_class": "character_or_control"}),
            ("key_up", 310, {"key_class": "character_or_control"}),
            ("pointer", 350, {"x": 10, "y": 10, "pointer_type": "mouse"}),
            ("pointer", 400, {"x": 13, "y": 14, "pointer_type": "mouse"}),
            ("scroll", 450, {"delta": 80}),
            ("task", 500, {"action": "completed"}),
        ]
        for event_type, elapsed, payload in events:
            rows.append({
                "session_id": session, "participant_code": f"P{participant}",
                "label": label, "task_id": "copy", "event_type": event_type,
                "elapsed_ms": elapsed, "payload": payload
            })
    return pd.DataFrame(rows)

def test_extracts_dwell_flight_pointer_and_scroll_features():
    result = extract_session_features(frame())
    first = result.iloc[0]
    assert first["key_down_count"] == 2
    assert first["dwell_ms_mean"] == 75
    assert first["flight_ms_mean"] == 60
    assert first["pointer_path_length"] == 5
    assert first["scroll_abs_total"] == 80

def test_load_events_rejects_raw_typed_text(tmp_path):
    data = frame()
    data["payload"] = data["payload"].map(json.dumps)
    data.loc[0, "payload"] = json.dumps({"raw_text": "secret"})
    path = tmp_path / "events.csv"
    data.to_csv(path, index=False)
    with pytest.raises(ValueError, match="prohibited"):
        load_events(path)

def test_load_events_requires_schema(tmp_path):
    path = tmp_path / "bad.csv"
    pd.DataFrame({"session_id": ["x"]}).to_csv(path, index=False)
    with pytest.raises(ValueError, match="Missing required"):
        load_events(path)

def test_load_events_rejects_mixed_labels_within_session(tmp_path):
    data = frame()
    data["payload"] = data["payload"].map(json.dumps)
    data.loc[1, "label"] = "unexpected_condition"
    path = tmp_path / "mixed.csv"
    data.to_csv(path, index=False)
    with pytest.raises(ValueError, match="multiple label"):
        load_events(path)
