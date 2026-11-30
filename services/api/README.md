# API

FastAPI ingestion scaffold. It validates event schemas but deliberately does not persist data yet.

## Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

`GET /health` reports service status. `POST /v1/events/batch` validates batches and returns an acknowledgement. Storage, authentication, authorization, encryption, audit logging, deletion workflows, and retention enforcement must be designed and reviewed before any real collection.
