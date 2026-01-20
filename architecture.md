# Backend Architecture

This service ingests architecture definition YAML files, validates them against
the JSON schema, stores versioned documents in MongoDB, and exposes REST and
SSE endpoints for the frontend.

## Components

- `app/main.py` initializes the FastAPI app, CORS, logging, and scheduler.
- `app/api/routes.py` defines the REST API and SSE endpoint.
- `app/api/sse.py` manages SSE connections and broadcasts.
- `app/scheduler.py` schedules periodic sync jobs.
- `app/sync.py` fetches and processes GitHub PR content.
- `app/services/architecture.py` validates and upserts documents with versioning.
- `app/services/convert_and_validate.py` validates against JSON schema.
- `app/services/github_export.py` pushes YAML updates back to GitHub when enabled.
- `app/database.py` holds MongoDB connection and index setup.

## Sync flow

1. Scheduler or manual trigger calls `sync_github_architectures`.
2. Repo configs are loaded from MongoDB.
3. Approved PRs are scanned for YAML files (optionally filtered by path).
4. YAML is parsed to a dict and validated against `schema/architecture-schema.json`.
5. Content is upserted with a deterministic ID and version number.
6. Sync results are written to `aar_sync_logs` and broadcast over SSE.

## Architecture ID and versioning

Documents use deterministic IDs based on architecture name and content hash.

```
{slug}-{hash8}
```

- `slug`: lowercased `architecture.name` with non-alphanumerics replaced by `-`
- `hash8`: first 8 chars of the SHA-256 hash of the content

Properties:
- Same content generates the same ID (idempotent uploads).
- Different content creates a new ID and increments the version number.
- Versions are tracked per architecture name.

## Data model (MongoDB)

Collections are prefixed with `aar_` to avoid conflicts.

- `aar_architectures`: versioned architecture documents
- `aar_processed_prs`: PRs already processed for sync
- `aar_repo_configs`: repo sync configuration and credentials
- `aar_sync_logs`: per-sync result logs
- `aar_jobs`: APScheduler job store

## Validation and schema

Validation uses the JSON schema in `schema/architecture-schema.json`.
Samples live in `samples/` and can be converted to JSON with the converter
service or the helper scripts.

## GitHub export on save

Updates can be pushed back to GitHub when the repo config provides a token and
the request enables `push_to_repo`. The backend writes the YAML content to the
target branch and stores source metadata in MongoDB.

## Observability

- Health check at `GET /api/v1/health` verifies DB and scheduler status.
- Structured logs are emitted via `app/logging_config.py`.
