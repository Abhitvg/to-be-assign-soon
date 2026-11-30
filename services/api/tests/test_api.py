from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def sample_event(**overrides):
    event = {
        "session_id": "session-123456",
        "participant_code": "P-0001",
        "task_id": "copy",
        "event_type": "key_down",
        "elapsed_ms": 125,
        "payload": {"key_class": "character_or_control"},
    }
    event.update(overrides)
    return event

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_valid_batch_is_acknowledged_but_not_persisted():
    response = client.post("/v1/events/batch", json={"events": [sample_event()]})
    assert response.status_code == 200
    assert response.json()["accepted"] == 1
    assert response.json()["persistence"] == "disabled"

def test_raw_text_payload_is_rejected():
    event = sample_event(payload={"raw_text": "participant typed this"})
    response = client.post("/v1/events/batch", json={"events": [event]})
    assert response.status_code == 422

def test_unknown_event_field_is_rejected():
    event = sample_event(unapproved_field="unexpected")
    response = client.post("/v1/events/batch", json={"events": [event]})
    assert response.status_code == 422

def test_pointer_event_requires_coordinate_metadata():
    event = sample_event(event_type="pointer", payload={"x": 12, "y": 15})
    response = client.post("/v1/events/batch", json={"events": [event]})
    assert response.status_code == 422
