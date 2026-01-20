# Project Architecture

## Overview

This project is a Proof of Concept (POC) for an **Architecture Synchronization System** ("ArchSync"). It requires syncing architectural definition files (YAML) from a GitHub repository to a local MongoDB database and presenting them in a web dashboard.

## Technology Stack

### Backend

- **Framework**: FastAPI (Python 3.12+)
- **Server**: Uvicorn (ASGI server)
- **Database**: MongoDB
  - `motor` (v3.x) - Async MongoDB driver for FastAPI operations
  - `pymongo` (v4.x) - Synchronous driver for APScheduler job storage
- **Scheduling**: APScheduler (AsyncIOScheduler with MongoDBJobStore)
- **HTTP Client**: `httpx` (Async HTTP client)
- **Validation**: Pydantic v2 (data validation and serialization)
- **YAML Parsing**: PyYAML
- **Key Libraries**: PyGitHub (GitHub API integration)

### Frontend

- **Framework**: React 18.2+
- **Language**: TypeScript 5.9+
- **Build Tool**: Vite 5.x
- **UI Library**: Ant Design (antd) 5.12+
- **HTTP Client**: Axios 1.6+
- **Routing**: React Router DOM 6.20+
- **Real-time**: Server-Sent Events (SSE) via native EventSource API

## MongoDB Database Architecture

### Database Name

- **Production**: `archsync_db` (configurable via `DB_NAME` env var)

### Collections

#### 1. `aar_architectures` Collection

Primary collection storing synchronized architecture definition files. (Prefixed with `aar_` to avoid conflicts with existing collections.)

**Schema Definition:**

```javascript
{
  _id: String,              // Unique identifier (slug-hash)
  name: String,             // Architecture name
  content: Object,          // Parsed YAML content as JSON
  yaml_content: String,     // YAML content for export/push
  sha: String,              // Content SHA-256 hash
  version: Number,          // Version number (default: 1)
  status: String,           // "draft" | "validated"
  last_updated: ISODate,    // Timestamp of last update (UTC)
  source_repo: String,      // (Optional) Source repo owner/name
  source_pr: Number,        // (Optional) Source PR number
  source_user: String,      // (Optional) Source GitHub user
  source_filename: String   // (Optional) Repo file path
}
```

**Indexes:**

- `name` (ascending) - Fast lookups by architecture name
- `sha` (ascending) - Git SHA-based change detection
- `status` (ascending) - Filter by validation status
- `last_updated` (ascending) - Chronological queries and sorting
- `{name: 1, version: -1}` (compound) - Latest version queries per name

**Example Document:**

```json
{
  "_id": "user-service-architecture-a1b2c3d4",
  "name": "User Service Architecture",
  "content": {
    "architecture": {
      "name": "User Service Architecture",
      "version": "1.0.0",
      "type": "microservice",
      "components": [
        {
          "id": "user-api",
          "type": "rest-api",
          "technology": "FastAPI",
          "port": 8080,
          "dependencies": ["user-database", "auth-service"]
        },
        {
          "id": "user-database",
          "type": "database",
          "technology": "PostgreSQL",
          "version": "15.x"
        }
      ],
      "communication": [
        {
          "from": "user-api",
          "to": "user-database",
          "protocol": "TCP",
          "port": 5432
        }
      ],
      "deployment": {
        "strategy": "rolling-update",
        "replicas": 3,
        "resources": {
          "cpu": "500m",
          "memory": "512Mi"
        }
      }
    },
    "metadata": {
      "owner": "platform-team",
      "created": "2024-01-15T10:30:00Z",
      "tags": ["production", "critical"]
    }
  },
  "yaml_content": "architecture:\n  name: \"User Service Architecture\"\n  ...",
  "sha": "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0",
  "version": 1,
  "status": "validated",
  "last_updated": ISODate("2026-01-13T08:45:23.000Z"),
  "source_repo": "organization/architecture-repo",
  "source_pr": 42,
  "source_user": "octocat",
  "source_filename": "architectures/user-service-architecture.yaml"
}
```

#### 2. `aar_jobs` Collection

APScheduler job storage for scheduled sync tasks. (Prefixed with `aar_` to avoid conflicts.)

**Schema Definition:**

```javascript
{
  _id: String,              // Job ID (e.g., "github_sync_job")
  next_run_time: Number,    // Unix timestamp of next execution
  job_state: Binary         // Serialized job state (pickle format)
}
```

**Managed By**: APScheduler automatically manages this collection

#### 3. `aar_processed_prs` Collection

Tracks GitHub Pull Requests that have been successfully processed to ensure idempotency. (Prefixed with `aar_` to avoid conflicts.)

**Schema Definition:**

```javascript
{
  _id: Number,             // GitHub PR Number
  repo_name: String,       // Repository name (owner/repo)
  pr_title: String,        // Title of the PR
  pr_state: String,        // "open" | "closed"
  is_merged: Boolean,      // Whether PR has been merged
  review_status: String,   // "APPROVED" | "CHANGES_REQUESTED" | "COMMENTED" | "PENDING" | "DISMISSED"
  head_sha: String,        // HEAD commit SHA for change detection
  merged_at: ISODate,      // (Optional) Merge timestamp
  processed_at: ISODate    // Timestamp when processed by ArchSync
}
```

**Indexes:**

- `repo_name` (ascending) - Filter by repository
- `pr_state` (ascending) - Filter by PR state
- `review_status` (ascending) - Filter by review status
- `processed_at` (ascending) - Chronological queries
- `{repo_name: 1, pr_state: 1}` (compound) - Repository-specific state queries

#### 4. `aar_repo_configs` Collection

Stores configuration for multiple GitHub repositories to sync from. (Prefixed with `aar_` to avoid conflicts.)

**Schema Definition:**

```javascript
{
  _id: String,                    // Unique ID (slugified repo name)
  repo_url: String,               // Repository in "owner/repo" format
  github_token: String,           // Personal Access Token for this repo
  branch: String,                 // Branch to sync from (default: "main")
  path_filter: String,            // (Optional) Path prefix filter for YAML files
  sync_interval_minutes: Number,  // Sync interval in minutes (default: 5)
  max_closed_prs: Number,         // Max closed PRs to scan (default: 50)
  enabled: Boolean,               // Whether sync is enabled (default: true)
  last_synced_at: ISODate,        // (Optional) Last successful sync timestamp
  created_at: ISODate,            // When config was created
  updated_at: ISODate             // When config was last updated
}
```

**Indexes:**

- `repo_url` (unique) - Unique repository identifier
- `enabled` (ascending) - Filter enabled/disabled repos
- `last_synced_at` (ascending) - Track sync freshness

**Example Document:**

```json
{
  "_id": "organization-architecture-repo",
  "repo_url": "organization/architecture-repo",
  "github_token": "ghp_xxxx...",
  "branch": "main",
  "path_filter": "architectures/",
  "sync_interval_minutes": 5,
  "max_closed_prs": 50,
  "enabled": true,
  "last_synced_at": ISODate("2026-01-16T10:30:00.000Z"),
  "created_at": ISODate("2026-01-15T08:00:00.000Z"),
  "updated_at": ISODate("2026-01-15T08:00:00.000Z")
}
```

#### 5. `aar_sync_logs` Collection

Logs each sync operation for auditing and debugging. (Prefixed with `aar_` to avoid conflicts.)

**Schema Definition:**

```javascript
{
  _id: String,                // Unique log ID (auto-generated)
  repo_id: String,            // Reference to repo_configs._id
  repo_url: String,           // Repository URL (for quick reference)
  status: String,             // "success" | "partial" | "error" | "running"
  started_at: ISODate,        // When sync started
  completed_at: ISODate,      // (Optional) When sync completed
  duration_seconds: Number,   // (Optional) Sync duration
  stats: {                    // Sync statistics
    processed: Number,        // PRs processed
    imported: Number,         // Architectures imported
    tracking_only: Number,    // PRs tracked without arch files
    skipped: Number,          // Unchanged architectures
    errors: Number,           // Error count
    change_reasons: [String]  // List of detected changes
  },
  error_message: String       // (Optional) Error details if failed
}
```

**Indexes:**

- `repo_id` (ascending) - Filter by repository
- `repo_url` (ascending) - Filter by URL
- `status` (ascending) - Filter by status
- `started_at` (ascending) - Chronological queries
- `{repo_id: 1, started_at: -1}` (compound) - Latest syncs per repo

**Example Document:**

```json
{
  "_id": "a1b2c3d4",
  "repo_id": "organization-architecture-repo",
  "repo_url": "organization/architecture-repo",
  "status": "success",
  "started_at": ISODate("2026-01-16T10:30:00.000Z"),
  "completed_at": ISODate("2026-01-16T10:30:15.000Z"),
  "duration_seconds": 15.23,
  "stats": {
    "processed": 5,
    "imported": 2,
    "tracking_only": 1,
    "skipped": 2,
    "errors": 0,
    "change_reasons": ["new_pr", "review:PENDING->APPROVED"]
  },
  "error_message": null
}
```

### Connection Architecture

```text
┌─────────────────────────────────────────┐
│          FastAPI Application            │
├─────────────────────────────────────────┤
│                                         │
│  ┌─────────────────┐  ┌──────────────┐ │
│  │  AsyncIOMotor   │  │   PyMongo    │ │
│  │  (async client) │  │ (sync client)│ │
│  └────────┬────────┘  └──────┬───────┘ │
│           │                   │         │
└───────────┼───────────────────┼─────────┘
            │                   │
            ▼                   ▼
┌───────────────────────────────────────────────────┐
│                   MongoDB Server                   │
├───────────────────────────────────────────────────┤
│  ┌────────────────┐  ┌────────────────┐  ┌──────────┐ │
│  │aar_architectures│  │aar_repo_configs│  │aar_jobs  │ │
│  │   collection   │  │   collection   │  │collection│ │
│  └────────────────┘  └────────────────┘  └──────────┘ │
│                                                       │
│  ┌────────────────┐  ┌────────────────┐              │
│  │aar_processed_prs│  │ aar_sync_logs │              │
│  │   collection   │  │   collection   │              │
│  └────────────────┘  └────────────────┘              │
└───────────────────────────────────────────────────┘
```

## Architecture JSON Schema

### Standard Architecture Definition Schema

The YAML files synchronized from GitHub should conform to this schema:

```yaml
architecture:
  name: string (required)
  version: string (required, semver format)
  type: enum [microservice, monolith, serverless, event-driven, layered]
  description: string

  components:
    - id: string (required, unique)
      name: string
      type: enum [rest-api, graphql-api, database, cache, queue, gateway, etc.]
      technology: string (e.g., "FastAPI", "PostgreSQL", "Redis")
      version: string
      port: number
      dependencies: array[string] (references to other component IDs)
      configuration:
        key: value pairs
      resources:
        cpu: string
        memory: string
        storage: string

  communication:
    - from: string (component ID)
      to: string (component ID)
      protocol: enum [HTTP, gRPC, TCP, WebSocket, AMQP, etc.]
      port: number
      async: boolean
      description: string

  deployment:
    strategy: enum [rolling-update, blue-green, canary, recreate]
    replicas: number
    platform: string (e.g., "Kubernetes", "Docker Swarm", "ECS")
    resources:
      cpu: string
      memory: string
    health_checks:
      liveness: string
      readiness: string

  security:
    authentication: enum [jwt, oauth2, api-key, basic-auth, none]
    authorization: enum [rbac, abac, acl]
    encryption:
      in_transit: boolean
      at_rest: boolean
    secrets_management: string

metadata:
  owner: string (team or individual)
  created: datetime (ISO 8601)
  updated: datetime (ISO 8601)
  tags: array[string]
  compliance: array[string] (e.g., ["GDPR", "HIPAA", "SOC2"])
  documentation_url: string
```

**Note**: The backend stores additional source metadata (`source_repo`, `source_pr`, `source_user`, `source_filename`) and `yaml_content` in MongoDB. These fields are not part of the JSON schema.

### Example Architecture YAML

```yaml
architecture:
  name: "E-Commerce Order Service"
  version: "2.1.0"
  type: microservice
  description: "Handles order processing and fulfillment"

  components:
    - id: order-api
      name: "Order REST API"
      type: rest-api
      technology: FastAPI
      version: "0.100.0"
      port: 8080
      dependencies: [order-db, redis-cache, payment-service]
      configuration:
        max_concurrent_orders: 1000
        timeout_seconds: 30
      resources:
        cpu: "1000m"
        memory: "1Gi"

    - id: order-db
      name: "Order Database"
      type: database
      technology: PostgreSQL
      version: "15.2"
      port: 5432
      resources:
        cpu: "2000m"
        memory: "4Gi"
        storage: "100Gi"

    - id: redis-cache
      name: "Redis Cache"
      type: cache
      technology: Redis
      version: "7.0"
      port: 6379

  communication:
    - from: order-api
      to: order-db
      protocol: TCP
      port: 5432
      async: false

    - from: order-api
      to: payment-service
      protocol: HTTP
      port: 8081
      async: true
      description: "Asynchronous payment processing"

  deployment:
    strategy: rolling-update
    replicas: 5
    platform: Kubernetes
    resources:
      cpu: "4000m"
      memory: "8Gi"
    health_checks:
      liveness: "/health/live"
      readiness: "/health/ready"

  security:
    authentication: jwt
    authorization: rbac
    encryption:
      in_transit: true
      at_rest: true
    secrets_management: "HashiCorp Vault"

metadata:
  owner: "platform-team"
  created: "2024-01-15T10:30:00Z"
  updated: "2026-01-10T14:20:00Z"
  tags: ["production", "critical", "pci-compliant"]
  compliance: ["PCI-DSS", "SOC2"]
  documentation_url: "https://docs.company.com/architectures/order-service"
```

## System Components

### 1. Backend (`/backend`)

The backend serves as the core logic provider and data manager.

#### API Layer (`app/api/`)

Exposes REST endpoints and Server-Sent Events (SSE) for real-time updates.

**Endpoints:**

**Core:**
- `GET /` - Root health check
- `GET /api/v1/health` - Detailed health check (database, scheduler status)
- `POST /api/v1/sync/trigger` - Manual sync trigger (all repos)
- `GET /api/v1/events` - SSE endpoint for real-time updates

**Architectures:**
- `GET /api/v1/architectures` - List all architectures (paginated, limit: 100)
- `GET /api/v1/architectures/{id}` - Get specific architecture by ID
- `GET /api/v1/architectures/latest/all` - Get latest version of each architecture
- `GET /api/v1/architectures/versions/{name}` - Get all versions by name
- `GET /api/v1/architectures/diff` - Compare two architecture versions
- `GET /api/v1/architectures/{id}/markdown` - Export architecture as Markdown
- `GET /api/v1/architectures/{id}/yaml` - Export architecture as YAML
- `GET /api/v1/architectures/{id}/pr-info` - Get PR source info
- `PUT /api/v1/architectures/{id}` - Update architecture content (optional `push_to_repo=true`)
- `POST /api/v1/architectures/{id}/validate` - Validate architecture content
- `POST /api/v1/architectures/uploadjson` - Upload JSON-wrapped YAML
- `POST /api/v1/architectures/uploadyaml` - Upload raw YAML

**Dashboard:**
- `GET /api/v1/dashboard/stats` - Dashboard statistics (counts by status)
- `GET /api/v1/dashboard/pr-stats` - PR statistics aggregation

**Repository Management:**
- `GET /api/v1/repos` - List all configured repositories
- `POST /api/v1/repos` - Add new repository configuration
- `GET /api/v1/repos/{repo_id}` - Get specific repository config
- `PUT /api/v1/repos/{repo_id}` - Update repository configuration
- `DELETE /api/v1/repos/{repo_id}` - Delete repository configuration
- `POST /api/v1/repos/{repo_id}/sync` - Trigger sync for specific repository

**Sync Logs:**
- `GET /api/v1/sync-logs` - List all sync logs (paginated)
- `GET /api/v1/sync-logs/{log_id}` - Get specific sync log
- `GET /api/v1/repos/{repo_id}/sync-logs` - Get logs for specific repository

**Pull Requests:**
- `GET /api/v1/prs` - List tracked PRs across all repos

**Real-time Events (SSE):**

- `sync_status` - Broadcast when sync completes with status and message

#### Scheduler (`app/scheduler.py`)

Runs a background job every 5 minutes to trigger the synchronization process.

- **Note**: Uses a synchronous `MongoClient` for job persistence to maintain compatibility with APScheduler.
- **Job ID**: `github_sync_job`
- **Interval**: 5 minutes
- **Action**: HTTP POST to `/api/v1/sync/trigger` or direct function call on failure

#### Sync Logic (`app/sync.py`)

Contains the business logic for polling GitHub and processing files.

- **Implementation**:
  - Connects to GitHub via PyGitHub using `GITHUB_TOKEN`.
  - Uses `repo_configs` to select repo, branch, and optional path filters.
  - Scans **Open** and **Closed** PRs for changes (based on stored PR state/sha).
  - Checks against `processed_prs` collection to avoid duplicates and track changes.
  - Downloads `.yaml` files from qualifying PRs.
  - Validates content using `ArchitectureService`.
  - Upserts to MongoDB, storing YAML and source metadata (repo, PR, user, filename).
  - Records the PR as processed.

#### Database (`app/database.py`)

Configures the asynchronous `AsyncIOMotorClient` for high-performance API operations.

- **Functions**:
  - `get_db()` - Returns database instance
  - `init_indexes()` - Creates performance indexes on startup

#### Models (`app/models.py`)

Pydantic models for data validation:

- `ArchitectureFile` - Main architecture document model
- `TaskLog` - Logging model for task execution
- `ProcessedPR` - GitHub PR tracking model
- `ReviewStatus` - Enum for PR review states
- `SyncStatus` - Enum for sync operation states
- `RepoConfig` - Repository configuration model
- `RepoConfigCreate` - Create request model for repos
- `RepoConfigUpdate` - Update request model for repos
- `SyncLog` - Sync operation log model

### 2. Frontend (`/frontend`)

The frontend provides a user interface to view synchronized architectures and system status.

#### Pages

- **`Dashboard` (`Dashboard.tsx`)**:
  - Real-time statistics (active architectures, pending syncs, total files)
  - PR status overview (approved, changes requested, merged counts)
  - Recent PR activity table
  - Recent sync activity table with sync logs
  - SSE connection for live sync status updates
  - Auto-refresh on sync completion

- **`Architectures` (`Architectures.tsx`)**:
  - Paginated table view of all architectures
  - Columns: Name, Version, Status, Last Updated, Actions
  - Manual refresh button
  - Error handling with user feedback

- **`ArchitectureVersions` (`ArchitectureVersions.tsx`)**:
  - View all versions of a specific architecture
  - Select two versions for comparison
  - Navigate to diff view

- **`VersionDiff` (`VersionDiff.tsx`)**:
  - Side-by-side comparison using Monaco DiffEditor
  - Change statistics (additions, deletions, modifications)
  - Detailed change list

- **`ArchitectureEditor` (`ArchitectureEditor.tsx`)**:
  - JSON editor with validation and save
  - Markdown preview (GFM tables) with copy/download export
  - Optional GitHub push on save when source metadata is available

- **`Repositories` (`Repositories.tsx`)**:
  - CRUD operations for GitHub repository configurations
  - Configure repo URL, PAT, branch, path filter, sync interval
  - Enable/disable sync per repository
  - Manual sync trigger per repository
  - View sync logs per repository

#### Shared Components

- **`MainLayout` (`MainLayout.tsx`)**:
  - Responsive sidebar navigation
  - Menu items: Dashboard, Architectures, Repositories

- **`Types` (`src/types.ts`)**:
  - TypeScript interfaces matching backend Pydantic models
  - `ArchitectureFile`, `TaskLog`, `ProcessedPR`, `PRStats`
  - `RepoConfig`, `RepoConfigCreate`, `RepoConfigUpdate`
  - `SyncLog`, `SyncStatus`
  - Helper functions: `getReviewStatusColor()`, `getSyncStatusColor()`

#### Hooks

- **`useSSE` (`hooks/useSSE.ts`)**:
  - Custom hook for SSE connection management
  - Auto-reconnection on errors
  - Event-based message handling

#### Configuration (`src/config.ts`)

- Environment-based API URL configuration
- Supports `VITE_API_URL` environment variable

## Data Flow

### 1. Scheduled Sync Flow

```text
┌──────────────┐      Every 5 min      ┌────────────────┐
│  APScheduler │─────────────────────→│ trigger_sync_  │
│              │                       │   loopback()   │
└──────────────┘                       └────────┬───────┘
                                               │
                                               ▼
                                    ┌────────────────────┐
                                    │ HTTP POST          │
                                    │ /api/v1/sync/trigger  │
                                    └─────────┬──────────┘
                                              │
                                              ▼
                                    ┌────────────────────┐
                                    │ sync_github_       │
                                    │ architectures()    │
                                    └─────────┬──────────┘
                                              │
                    ┌─────────────────────────┼──────────────────────┐
                    ▼                         ▼                      ▼
            ┌──────────────┐        ┌───────────────┐      ┌────────────────┐
            │ Fetch from   │        │ Parse YAML    │      │ Validate       │
            │ GitHub       │───────→│ to JSON       │─────→│ Schema         │
            └──────────────┘        └───────────────┘      └────────┬───────┘
                                                                     │
                                                                     ▼
                                                           ┌──────────────────┐
                                                           │ Upsert to MongoDB│
                                                           │ (by SHA)         │
                                                           └─────────┬────────┘
                                                                     │
                                                                     ▼
                                                           ┌──────────────────┐
                                                           │ Broadcast SSE    │
                                                           │ sync_status      │
                                                           └──────────────────┘
```

### 2. Data Retrieval Flow

```text
┌──────────────┐                      ┌──────────────┐
│   Frontend   │                      │   Backend    │
│  Dashboard   │                      │   FastAPI    │
└──────┬───────┘                      └──────┬───────┘
       │                                     │
       │ GET /api/v1/dashboard/stats            │
       │────────────────────────────────────→│
       │                                     │
       │                                     │ count_documents()
       │                                     │ by status
       │                                     ▼
       │                              ┌─────────────┐
       │                              │  MongoDB    │
       │                              │ aggregation │
       │                              └──────┬──────┘
       │                                     │
       │ ←────────────────────────────────── │
       │   {total_files, active, pending}    │
       │                                     │
       ▼                                     │
┌──────────────┐                            │
│   Update UI  │                            │
│   Statistics │                            │
└──────────────┘                            │
```

### 3. Real-time Update Flow

```text
┌──────────────┐         SSE Connection        ┌──────────────┐
│   Frontend   │◄──────────────────────────────│   Backend    │
│  (EventSource│                               │   SSE        │
│    client)   │                               │  Manager     │
└──────┬───────┘                               └──────▲───────┘
       │                                              │
       │ Listening on /api/v1/events                    │
       │                                              │
       │                                    ┌─────────┴─────────┐
       │                                    │ Sync completes    │
       │                                    │ broadcast()       │
       │                                    └───────────────────┘
       │                                              │
       │ ◄────────────────────────────────────────────┘
       │   event: sync_status
       │   data: {status, message}
       │
       ▼
┌──────────────┐
│ Show Alert   │
│ Refresh Data │
└──────────────┘
```

## Configuration

### Environment Variables

#### Backend (`.env`)

```bash
# MongoDB Configuration (required)
MONGO_URL=mongodb://username:password@localhost:27017
DB_NAME=archsync_db

# GitHub Configuration (optional - repos can be managed via UI/API)
# Only needed for legacy mode when no repos are configured in MongoDB
GITHUB_TOKEN=ghp_your_token_here
GITHUB_REPO=organization/repository

# Sync Configuration
MAX_CLOSED_PRS=50              # Max closed PRs to scan (default: 50)
SYNC_INTERVAL_MINUTES=5        # Sync interval in minutes (default: 5)

# Application URLs
WEB_UI_URL=http://localhost:5173
API_URL=http://localhost:8003
```

**Note:** `GITHUB_TOKEN` and `GITHUB_REPO` are now optional. Repositories can be configured via the `/repositories` UI page or the `/api/v1/repos` API endpoints. Each repository stores its own PAT and configuration in MongoDB.

#### Frontend (`.env`)

```bash
# Backend API URL
VITE_API_URL=http://localhost:8003
```

### Ports & Services

- **Backend API**: `8003`
- **Frontend Dev Server**: `5173` (Vite default)
- **MongoDB**: `27017` (default)

### Dependencies Management

- **Backend**: `requirements.txt` + Python virtual environment (`.venv`)
- **Frontend**: `package.json` + `node_modules`

## Security Considerations

1. **CORS**: Configured to allow only `WEB_UI_URL` origin
2. **Environment Variables**: Credentials stored in `.env` files (not committed)
3. **MongoDB**: Supports authentication and connection string credentials
4. **GitHub Token**: Required for private repository access
5. **Input Validation**: Pydantic models validate all API inputs
6. **Error Handling**: Sensitive information not exposed in error messages

## Performance Optimizations

1. **Database Indexes**: Automatic index creation on startup
2. **Async Operations**: Motor for non-blocking database operations
3. **Connection Pooling**: MongoDB drivers manage connection pools automatically
4. **Pagination**: Architecture listing limited to 100 results
5. **SSE**: Efficient real-time updates without polling
6. **Caching Strategy**: (Future) Redis cache for frequently accessed architectures

## Health & Monitoring

### Health Check Endpoint (`/api/v1/health`)

Returns:

```json
{
  "status": "healthy" | "degraded" | "unhealthy",
  "database": "connected" | "disconnected",
  "scheduler": "running" | "stopped" | "error"
}
```

### Logging

- **Logger Name**: `archsync.*`
- **Modules**: `archsync.api`, `archsync.scheduler`, `archsync.sync`, `archsync.database`
- **Format**: `%(asctime)s - %(name)s - %(levelname)s - %(message)s`
- **Level**: INFO (APScheduler: WARNING)

## Future Enhancements

1. **GitHub Integration**: [Completed] Sync implementation with PyGitHub for Approved PRs
2. **Schema Validation**: JSON Schema validation for architecture files
3. **Versioning**: [Completed] Track version history of architecture changes
4. **Diff View**: [Completed] Compare versions and visualize changes with Monaco DiffEditor
5. **Multi-Repository Support**: [Completed] Sync from multiple GitHub repos with individual configs
6. **Sync Logging**: [Completed] Detailed sync logs per repository with statistics
7. **API Versioning**: [Completed] Added /api/v1/ prefix for all endpoints
8. **Search & Filtering**: Full-text search across architectures
9. **Export**: [Completed] Markdown and YAML export (PDF/Diagrams still pending)
10. **Authentication**: User authentication and role-based access control
11. **Webhooks**: GitHub webhooks for instant sync on file changes (requires public endpoint)
12. **Architecture Visualization**: Generate diagrams from architecture definitions
