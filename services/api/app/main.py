from datetime import datetime, timezone
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="Research Collection API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

class Event(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: str = Field(min_length=8, max_length=80)
    participant_code: str = Field(min_length=4, max_length=80)
    task_id: str = Field(pattern=r"^[a-z0-9_-]{1,40}$")
    event_type: Literal["key_down", "key_up", "pointer", "scroll", "task"]
    elapsed_ms: int = Field(ge=0, le=86_400_000)
    payload: dict[str, str | int | float | bool] = Field(default_factory=dict)

class EventBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    events: list[Event] = Field(min_length=1, max_length=10000)

ALLOWED_PAYLOAD_KEYS = {"key_class", "action", "value", "x", "y", "delta", "pointer_type"}
FORBIDDEN_PAYLOAD_KEYS = {"text", "raw_text", "key", "key_value", "character", "clipboard", "password"}

@app.get("/health")
def health():
    return {"status": "ok", "service": "research-collection-api"}

@app.post("/v1/events/batch")
def ingest(batch: EventBatch):
    # Validation-only mode: no persistence and no request-body logging.
    for event in batch.events:
        keys = set(event.payload)
        forbidden = keys & FORBIDDEN_PAYLOAD_KEYS
        unexpected = keys - ALLOWED_PAYLOAD_KEYS
        if forbidden or unexpected:
            raise HTTPException(
                status_code=422,
                detail="Payload contains prohibited or unsupported fields."
            )
        if event.event_type == "pointer" and not {"x", "y", "pointer_type"}.issubset(keys):
            raise HTTPException(status_code=422, detail="Pointer events require x, y and pointer_type.")
        if event.event_type == "scroll" and "delta" not in keys:
            raise HTTPException(status_code=422, detail="Scroll events require delta.")
    return {
        "accepted": len(batch.events),
        "received_at": datetime.now(timezone.utc).isoformat(),
        "persistence": "disabled",
        "notice": "Validated only. No durable research dataset was created."
    }
