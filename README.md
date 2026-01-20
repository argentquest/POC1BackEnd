# ArchSync Manager Backend

FastAPI service that syncs architecture definition YAML files from GitHub into
MongoDB and exposes the API used by the frontend.

## What this service does

- Syncs approved PRs and stores versioned architecture documents
- Provides REST APIs for listing, editing, diffing, and exporting YAML
- Streams sync status updates over Server-Sent Events (SSE)
- Manages repository configs and sync logs in MongoDB

## Stack

- Python 3.12, FastAPI, Uvicorn
- MongoDB with Motor/PyMongo
- APScheduler
- PyGitHub, httpx, PyYAML, Pydantic

## Local setup

Prerequisites:
- Python 3.12+
- MongoDB 4.4+

Create a virtual environment and install dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Configuration

Copy `.env.example` to `.env` and edit values as needed.

Common variables:
- `MONGO_URL` (default: mongodb://localhost:27017)
- `DB_NAME` (default: archsync_db)
- `WEB_UI_URL` (default: http://localhost:5173)
- `API_URL` (default: http://localhost:8003)
- `GITHUB_TOKEN` (optional if using repo configs)
- `GITHUB_REPO` (optional if using repo configs)
- `SYNC_INTERVAL_MINUTES` (default: 5)
- `MAX_CLOSED_PRS` (default: 50)
- `SAMPLES_DIR` (default: ./samples)

## Run

```bash
uvicorn app.main:app --reload --port 8003
```

Swagger UI is available at `http://localhost:8003/docs`.

## Tests

```bash
pytest
```

## Useful endpoints

- `GET /api/v1/health`
- `GET /api/v1/architectures/latest/all`
- `POST /api/v1/architectures/uploadyaml`
- `POST /api/v1/repos`
- `POST /api/v1/sync/trigger`
- `GET /api/v1/events`

## Repo layout (partial)

```
app/                # FastAPI app and services
samples/            # Sample architecture YAML
schema/             # JSON schema for validation
tests/              # Backend tests
```

## Architecture notes

See `architecture.md` for system flow, data model, and ID/version rules.
