# ArchSync Manager

<div align="center">

**Architecture Synchronization System**

A full-stack application for synchronizing architectural definition files (YAML) from GitHub to MongoDB with real-time monitoring dashboard.

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-20232A?style=flat&logo=react&logoColor=61DAFB)](https://reactjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-007ACC?style=flat&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-4EA94B?style=flat&logo=mongodb&logoColor=white)](https://www.mongodb.com/)

</div>

---

## 📋 Table of Contents

- [Features](#-features)
- [Technology Stack](#-technology-stack)
- [Prerequisites](#-prerequisites)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Running the Application](#-running-the-application)
- [API Documentation](#-api-documentation)
- [Project Structure](#-project-structure)
- [Architecture](#-architecture)
- [Contributing](#-contributing)
- [License](#-license)

## ✨ Features

- **Multi-Repository Support**: Sync from multiple GitHub repositories with individual configurations
- **Automated Synchronization**: Scheduled sync from GitHub Approved PRs to MongoDB
- **GitHub Integration**: Automatically fetches and processes architecture files from approved Pull Requests
- **Real-time Updates**: Server-Sent Events (SSE) for live status notifications
- **Interactive Dashboard**: Monitor sync status, PR activity, and sync logs
- **Architecture Management**: View, filter, and manage architecture definition files
- **Version History**: Track all versions of each architecture with diff comparison
- **Version Diff Viewer**: Side-by-side comparison using Monaco DiffEditor
- **Markdown Preview & Export**: Render architecture docs with tables and export to Markdown
- **YAML Export**: Export saved architectures back to YAML
- **GitHub Round-Trip**: Save edits and optionally push YAML updates to the source repo
- **Sync Logging**: Detailed logs for each sync operation with statistics
- **Repository Management UI**: Configure repos, PATs, branches, and sync intervals via UI
- **Health Monitoring**: Built-in health check endpoints for database and scheduler
- **Database Indexing**: Automatic index creation for optimal query performance
- **API Versioning**: RESTful API with /api/v1/ prefix
- **Type Safety**: Full TypeScript support in frontend with Pydantic validation in backend
- **Responsive UI**: Modern Ant Design components with mobile-friendly layout
- **Error Handling**: Comprehensive error handling with user-friendly notifications

## 🛠 Technology Stack

### Backend

- **Framework**: FastAPI (Python 3.12+)
- **Server**: Uvicorn ASGI server
- **Database**: MongoDB with Motor (async) and PyMongo (sync)
- **Scheduler**: APScheduler with MongoDB job store
- **Validation**: Pydantic v2
- **HTTP Client**: httpx (async)
- **YAML Parsing**: PyYAML

### Frontend

- **Framework**: React 18.2+ with TypeScript 5.9+
- **Build Tool**: Vite 5.x
- **UI Library**: Ant Design 5.12+
- **HTTP Client**: Axios
- **Routing**: React Router DOM
- **Real-time**: Server-Sent Events (SSE)
- **Markdown Rendering**: react-markdown + remark-gfm (tables)

## 📦 Prerequisites

Before you begin, ensure you have the following installed:

- **Python**: 3.12 or higher
- **Node.js**: 18.x or higher
- **MongoDB**: 4.4 or higher (local or remote instance)
- **Git**: For cloning the repository

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd POC1
```

### 2. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Frontend Setup

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install
```

## ⚙️ Configuration

### Backend Configuration

Create a `.env` file in the `backend` directory:

```bash
# Copy the example environment file
cp .env.example .env
```

Edit `.env` with your configuration:

```bash
# MongoDB Configuration
MONGO_URL=mongodb://localhost:27017
DB_NAME=archsync_db

# GitHub Configuration
GITHUB_TOKEN=ghp_your_token_here
GITHUB_REPO=organization/repository
# Optional: GITHUB_BRANCH=main (defaults to looking at PRs)
# Optional: GITHUB_PATH=architectures/ (defaults to scanning all yaml files in PR)

# Application URLs
WEB_UI_URL=http://localhost:5173
API_URL=http://localhost:8003
```

### Frontend Configuration

Create a `.env` file in the `frontend` directory:

```bash
# Copy the example environment file
cp .env.example .env
```

Edit `.env` with your configuration:

```bash
# Backend API URL
VITE_API_URL=http://localhost:8003
```

### MongoDB Setup

1. **Install MongoDB** (if not already installed):
   - Download from [mongodb.com](https://www.mongodb.com/try/download/community)
   - Or use Docker: `docker run -d -p 27017:27017 --name mongodb mongo:latest`

2. **Start MongoDB**:

   ```bash
   # If installed locally
   mongod

   # If using Docker
   docker start mongodb
   ```

3. **Verify Connection**:

   ```bash
   mongosh
   # Should connect to mongodb://localhost:27017
   ```

## 🏃 Running the Application

### Start Backend Server

```bash
cd backend

# Activate virtual environment if not already active
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # macOS/Linux

# Run the server
uvicorn app.main:app --reload --port 8003
```

The backend API will be available at `http://localhost:8003`

**API Documentation**: Visit `http://localhost:8003/docs` for interactive Swagger UI

### Start Frontend Development Server

```bash
cd frontend

# Run the development server
npm run dev
```

The frontend will be available at `http://localhost:5173`

### Verify Installation

1. **Check Backend Health**:

   ```bash
   curl http://localhost:8003/api/v1/health
   ```

   Expected response:

   ```json
   {
     "status": "healthy",
     "database": "connected",
     "scheduler": "running"
   }
   ```

2. **Access Dashboard**: Open browser to `http://localhost:5173`

### Initializing on a New MongoDB Database

The application auto-initializes on a fresh MongoDB database:

1. **Automatic Setup on Startup**

   When the backend starts, it automatically:
   - Creates the database if it doesn't exist (MongoDB creates on first write)
   - Creates indexes via `init_indexes()` for all collections
   - Validates configuration (warns if GitHub credentials not set)
   - Starts the scheduler for periodic sync jobs

2. **Configure Repositories via UI**

   Since GitHub credentials are optional, configure repos through the UI:
   - Navigate to `http://localhost:5173/repositories`
   - Click **Add Repository**
   - Enter: Repository URL (`owner/repo`), GitHub PAT, Branch, Sync interval
   - Click **Create**

3. **Trigger Initial Sync**

   Either:
   - Wait for the scheduled sync (based on configured interval)
   - Click **Sync Now** on the repository in the UI
   - Or via API: `POST http://localhost:8003/api/v1/repos/{repo_id}/sync`

4. **Collections Created Automatically**

   All collections are prefixed with `aar_` to avoid conflicts with existing data.

   | Collection | Created When |
   |------------|--------------|
   | `aar_architectures` | First architecture synced |
   | `aar_processed_prs` | First PR processed |
   | `aar_repo_configs` | First repo added via UI/API |
   | `aar_sync_logs` | First sync operation |
   | `aar_jobs` | APScheduler starts |

5. **Verify Initialization**

   ```bash
   curl http://localhost:8003/api/v1/health
   ```

   Expected response:
   ```json
   {"status": "healthy", "database": "connected", "scheduler": "running"}
   ```

## 📡 API Documentation

### Core Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Root health check |
| `GET` | `/api/v1/health` | Detailed health status |
| `POST` | `/api/v1/sync/trigger` | Manually trigger sync (all repos) |
| `GET` | `/api/v1/events` | SSE stream for real-time updates |

### Architecture Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/architectures` | List all architectures |
| `GET` | `/api/v1/architectures/{id}` | Get specific architecture |
| `GET` | `/api/v1/architectures/latest/all` | Get latest version of each architecture |
| `GET` | `/api/v1/architectures/versions/{name}` | Get all versions by name |
| `GET` | `/api/v1/architectures/diff` | Compare two architecture versions |
| `GET` | `/api/v1/architectures/{id}/markdown` | Export architecture as Markdown |
| `GET` | `/api/v1/architectures/{id}/yaml` | Export architecture as YAML |
| `GET` | `/api/v1/architectures/{id}/pr-info` | Get PR source info |
| `POST` | `/api/v1/architectures/{id}/validate` | Validate architecture content |
| `POST` | `/api/v1/architectures/uploadjson` | Upload JSON-wrapped YAML |
| `POST` | `/api/v1/architectures/uploadyaml` | Upload raw YAML |
| `GET` | `/api/v1/dashboard/stats` | Dashboard statistics |

### Repository Management Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/repos` | List all configured repositories |
| `POST` | `/api/v1/repos` | Add new repository configuration |
| `GET` | `/api/v1/repos/{id}` | Get specific repository config |
| `PUT` | `/api/v1/repos/{id}` | Update repository configuration |
| `DELETE` | `/api/v1/repos/{id}` | Delete repository configuration |
| `POST` | `/api/v1/repos/{id}/sync` | Trigger sync for specific repo |

### Sync Log Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/sync-logs` | List all sync logs |
| `GET` | `/api/v1/sync-logs/{id}` | Get specific sync log |
| `GET` | `/api/v1/repos/{id}/sync-logs` | Get logs for specific repo |

### Example Requests

**Get Dashboard Statistics**:

```bash
curl http://localhost:8003/api/v1/dashboard/stats
```

**Trigger Manual Sync**:

```bash
curl -X POST http://localhost:8003/api/v1/sync/trigger
```

**List Architectures**:

```bash
curl http://localhost:8003/api/v1/architectures
```

**Add a Repository**:

```bash
curl -X POST http://localhost:8003/api/v1/repos \
  -H "Content-Type: application/json" \
  -d '{
    "repo_url": "owner/repo",
    "github_token": "ghp_your_token",
    "branch": "main",
    "push_branch": "feature-branch",
    "sync_interval_minutes": 5
  }'
```

Note: `push_branch` is optional. If not set, edits are pushed to the same branch as `branch`.

**Get Sync Logs**:

```bash
curl http://localhost:8003/api/v1/sync-logs?limit=10
```

### Real-time Events (SSE)

Connect to `/api/v1/events` to receive real-time updates:

```javascript
const eventSource = new EventSource('http://localhost:8003/api/v1/events');

eventSource.addEventListener('sync_status', (event) => {
  const data = JSON.parse(event.data);
  console.log('Sync status:', data);
});
```

## 📁 Project Structure

```
POC1/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes.py          # API endpoints (REST + repo management)
│   │   │   └── sse.py             # Server-Sent Events manager
│   │   ├── services/
│   │   │   └── architecture.py    # Architecture service layer`r`n  ³   ³   ³   ÀÄÄ github_export.py   # GitHub YAML export helper`r`n  ³   ³   ³   ÀÄÄ markdown_generator.py # Architecture markdown generator
│   │   ├── config.py              # Configuration settings
│   │   ├── database.py            # MongoDB connection & indexes
│   │   ├── logging_config.py      # Logging configuration
│   │   ├── main.py                # FastAPI application
│   │   ├── models.py              # Pydantic models (incl. RepoConfig, SyncLog)
│   │   ├── scheduler.py           # APScheduler configuration
│   │   └── sync.py                # Multi-repo GitHub sync logic
│   ├── .env.example               # Environment variables template
│   ├── requirements.txt           # Python dependencies
│   └── README.md
│
├── frontend/
│   ├── src/
│   │   ├── assets/                # Static assets
│   │   ├── hooks/
│   │   │   └── useSSE.ts          # SSE connection hook
│   │   ├── layout/
│   │   │   └── MainLayout.tsx     # Main app layout (sidebar nav)
│   │   ├── pages/
│   │   │   ├── Architectures.tsx  # Architectures list page
│   │   │   ├── ArchitectureEditor.tsx    # Edit architecture
│   │   │   ├── ArchitectureVersions.tsx  # Version history
│   │   │   ├── Dashboard.tsx      # Dashboard with stats & logs
│   │   │   ├── Repositories.tsx   # Repository management UI
│   │   │   └── VersionDiff.tsx    # Version comparison view
│   │   ├── App.tsx                # Root component with routes
│   │   ├── config.ts              # Frontend configuration
│   │   ├── main.tsx               # Application entry point
│   │   └── types.ts               # TypeScript types (RepoConfig, SyncLog, etc.)
│   ├── .env.example               # Environment variables template
│   ├── package.json               # Node dependencies
│   ├── tsconfig.json              # TypeScript configuration
│   └── vite.config.ts             # Vite configuration
│
├── samples/                       # Sample architecture YAML files
├── schema/                        # JSON Schema definitions
├── architecture.md                # Detailed architecture documentation
└── README.md                      # This file
```

## 🏗 Architecture

### System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend                            │
│   React + TypeScript + Ant Design + SSE                    │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP/REST + SSE
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                         Backend                             │
│   FastAPI + Uvicorn + Pydantic + APScheduler               │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │   Routes     │    │  Scheduler   │    │   Sync       │  │
│  │   (REST)     │◄──►│  (5 min)     │◄──►│   Logic      │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│         │                    │                    │          │
│         └────────────────────┼────────────────────┘          │
│                              ▼                               │
│                    ┌──────────────────┐                      │
│                    │  AsyncIOMotor    │                      │
│                    │  (async driver)  │                      │
│                    └────────┬─────────┘                      │
└─────────────────────────────┼───────────────────────────────┘
                              │
                              ▼
                     ┌─────────────────┐
                     │    MongoDB      │
                     │  - architectures│
                     │  - jobs         │
                     └─────────────────┘
```

### Data Flow

1. **Scheduled Sync**: APScheduler triggers sync every 5 minutes
2. **GitHub Fetch**: Retrieves YAML architecture files (future implementation)
3. **Data Processing**: Parse YAML → Validate → Transform to JSON
4. **Database Storage**: Upsert to MongoDB with SHA-based change detection
5. **Real-time Broadcast**: Notify frontend via SSE
6. **UI Update**: Dashboard refreshes with latest statistics

For detailed architecture documentation, see [architecture.md](architecture.md).

## 🗄️ Database Schema

All collections are prefixed with `aar_` to avoid conflicts with existing MongoDB data.

### `aar_architectures` Collection

```javascript
{
  _id: String,              // Unique identifier (slug-hash)
  name: String,             // Architecture name from YAML
  content: Object,          // Parsed YAML content
  yaml_content: String,     // YAML content for export/push
  sha: String,              // Content SHA-256 hash
  version: Number,          // Version number
  status: String,           // "draft" | "validated"
  last_updated: ISODate,    // Last update timestamp
  source_repo: String,      // (Optional) Source repo owner/name
  source_pr: Number,        // (Optional) Source PR number
  source_user: String,      // (Optional) Source GitHub user
  source_filename: String   // (Optional) Repo file path
}
```

### `aar_repo_configs` Collection

```javascript
{
  _id: String,                    // Slugified repo name
  repo_url: String,               // "owner/repo" format
  github_token: String,           // Personal Access Token
  branch: String,                 // Branch to sync/pull from (default: "main")
  push_branch: String,            // Branch to push edits to (optional, defaults to branch)
  path_filter: String,            // Optional path prefix filter
  sync_interval_minutes: Number,  // Sync interval (default: 5)
  max_closed_prs: Number,         // Max closed PRs to scan (default: 50)
  enabled: Boolean,               // Sync enabled flag
  last_synced_at: ISODate,        // Last successful sync
  created_at: ISODate,
  updated_at: ISODate
}
```

### `aar_sync_logs` Collection

```javascript
{
  _id: String,                // Auto-generated log ID
  repo_id: String,            // Reference to repo_configs._id
  repo_url: String,           // Repository URL
  status: String,             // "success" | "partial" | "error" | "running"
  started_at: ISODate,
  completed_at: ISODate,
  duration_seconds: Number,
  stats: {
    processed: Number,
    imported: Number,
    errors: Number
  },
  error_message: String       // Error details if failed
}
```

**Indexes**:

- `aar_architectures`: name, sha, status, last_updated, {name: 1, version: -1}
- `aar_repo_configs`: repo_url (unique), enabled, last_synced_at
- `aar_sync_logs`: repo_id, status, started_at, {repo_id: 1, started_at: -1}

## 🧪 Development

### Backend Development

```bash
# Install development dependencies
pip install pytest pytest-asyncio httpx

# Run tests (when implemented)
pytest

# Format code
black app/

# Type checking
mypy app/
```

### Frontend Development

```bash
# Run linter
npm run lint

# Build for production
npm run build

# Preview production build
npm run preview
```

## 🐛 Troubleshooting

### Common Issues

**Backend won't start**:

- Ensure MongoDB is running: `mongosh` or `docker ps`
- Check Python version: `python --version` (should be 3.12+)
- Verify virtual environment is activated

**Frontend won't start**:

- Clear node_modules: `rm -rf node_modules && npm install`
- Check Node version: `node --version` (should be 18+)
- Verify .env file exists with correct API_URL

**SSE Connection Fails**:

- Check CORS configuration in backend
- Verify `WEB_UI_URL` in backend .env matches frontend URL
- Check browser console for CORS errors

**Database Connection Error**:

- Verify MongoDB is running on port 27017
- Check `MONGO_URL` in backend .env
- Test connection with `mongosh`

## 📈 Future Enhancements

- [x] Complete GitHub integration with PyGitHub
- [x] Version history tracking
- [x] Version diff view with Monaco DiffEditor
- [x] Multi-repository support with individual configs
- [x] Sync logging per repository
- [x] API versioning (/api/v1/)
- [ ] JSON Schema validation for architecture files
- [ ] Full-text search across architectures
- [x] Markdown and YAML export
- [ ] Export to PDF/Diagrams
- [ ] User authentication and RBAC
- [ ] GitHub webhooks for instant sync (requires public endpoint)
- [ ] Architecture visualization and diagram generation
- [ ] Docker containerization
- [ ] CI/CD pipeline setup

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Code Style

- **Backend**: Follow PEP 8, use Black for formatting
- **Frontend**: Follow Airbnb style guide, use ESLint
- Write clear commit messages
- Add tests for new features
- Update documentation as needed

## 📄 License

This project is a Proof of Concept (POC) for demonstration purposes.

## 📞 Support

For issues, questions, or contributions:

- Create an issue in the GitHub repository
- Contact the development team
- Check the [architecture documentation](architecture.md) for technical details

---

<div align="center">

**Built with ❤️ using FastAPI and React**

[Documentation](architecture.md) • [API Docs](http://localhost:8003/docs) • [Report Bug](../../issues)

</div>

## Change History

### 2026-01-16 - Multi-Repository Support

- Added multi-repository support with MongoDB-based configuration
- Created `repo_configs` collection for storing repository configurations
- Created `sync_logs` collection for tracking sync operations
- Added Repository Management UI page (`/repositories`)
- Added sync log display to Dashboard
- Made GITHUB_TOKEN/GITHUB_REPO environment variables optional
- Added API versioning with `/api/v1/` prefix
- Added Version Diff Viewer with Monaco DiffEditor
- Added environment validation at startup

### 2026-01-14 - GEMINI

- Implemented GitHub Integration to sync architectures from approved PRs.
- Added `ArchitectureService` to centralize validation and upsert logic.
- Added `ProcessedPR` model to track processed PRs in MongoDB to prevent duplicate processing.
- Configured PyGitHub to fetch YAML files from `argentquest/GitHubSync`.

### 2026-01-20 - Push Branch Support

- Added `push_branch` field to repo configuration for separate push/sync branches.
- Added branch selection UI in Architecture Editor for per-save branch override.
- UI now shows target branch input when GitHub push is enabled.
- Backend API accepts `target_branch` query parameter on PUT /architectures/{id}.
- Branch priority: query param > push_branch config > branch config.

### 2026-01-19 - Markdown + YAML Export

- Added Markdown preview/rendering with GFM table support.
- Added Markdown and YAML export endpoints.
- Store YAML alongside JSON content for exports and GitHub push.
- Capture source repo/PR/user/filename metadata for synced architectures.
- Optional GitHub push on save using repo configuration.
