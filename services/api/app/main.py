from datetime import datetime, timezone
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Research Collection API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

class Event(BaseModel):
    session_id: str = Field(min_length=8, max_length=80)
    participant_code: str = Field(min_length=4, max_length=80)
    task_id: str = Field(pattern=r"^[a-z0-9_-]{1,40}$")
    event_type: Literal["key_down", "key_up", "pointer", "scroll", "task"]
    elapsed_ms: int = Field(ge=0, le=86_400_000)
    payload: dict[str, str | int | float | bool] = Field(default_factory=dict)

class EventBatch(BaseModel):
    events: list[Event] = Field(min_length=1, max_length=10000)

@app.get("/health")
def health():
    return {"status": "ok", "service": "research-collection-api"}

@app.post("/v1/events/batch")
def ingest(batch: EventBatch):
    # Intentionally no persistent storage in this scaffold.
    # Configure institutional storage, access controls, retention and audit logging
    # only after ethics/security review. Never log request bodies here.
    allowed_payload_keys = {"key_class", "action", "value", "x", "y", "delta"}
    for event in batch.events:
        unexpected = set(event.payload) - allowed_payload_keys
        if unexpected:
            raise HTTPException(status_code=422, detail=f"Unsupported payload keys: {sorted(unexpected)}")
    return {
        "accepted": len(batch.events),
        "received_at": datetime.now(timezone.utc).isoformat(),
        "persistence": "disabled",
        "notice": "Events acknowledged in memory only; no durable research dataset was created."
    }
