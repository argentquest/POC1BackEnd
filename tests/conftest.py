import pytest
import os
from unittest.mock import AsyncMock, MagicMock

# Set env vars for testing BEFORE importing app modules
os.environ["MONGO_URL"] = "mongodb://test_mongo:27017"
os.environ["DB_NAME"] = "test_db"
os.environ["GITHUB_TOKEN"] = "test_token"
os.environ["GITHUB_REPO"] = "test/repo"
os.environ["SAMPLES_DIR"] = "./samples"

from app.main import app
# Import the module where db is defined so we can patch it
from app import database

from unittest.mock import AsyncMock, patch, MagicMock

@pytest.fixture
def mock_db():
    """Mock the database in all consuming modules."""
    mock_database = AsyncMock()

    # Create mock collections
    mock_architectures = AsyncMock()
    mock_processed_prs = AsyncMock()
    mock_repo_configs = AsyncMock()
    mock_sync_logs = AsyncMock()
    mock_jobs = AsyncMock()

    # Attach to mock_database for backwards compatibility
    mock_database.architectures = mock_architectures
    mock_database.processed_prs = mock_processed_prs
    mock_database.repo_configs = mock_repo_configs
    mock_database.sync_logs = mock_sync_logs
    mock_database.jobs = mock_jobs

    # Patch 'db' and collection accessors in all locations
    with patch("app.database.db", mock_database), \
         patch("app.database.architectures", mock_architectures), \
         patch("app.database.processed_prs", mock_processed_prs), \
         patch("app.database.repo_configs", mock_repo_configs), \
         patch("app.database.sync_logs", mock_sync_logs), \
         patch("app.api.routes.db", mock_database), \
         patch("app.api.routes.architectures", mock_architectures), \
         patch("app.api.routes.processed_prs", mock_processed_prs), \
         patch("app.api.routes.repo_configs", mock_repo_configs), \
         patch("app.api.routes.sync_logs", mock_sync_logs), \
         patch("app.services.architecture.db", mock_database), \
         patch("app.services.architecture.architectures", mock_architectures), \
         patch("app.sync.db", mock_database), \
         patch("app.sync.processed_prs", mock_processed_prs), \
         patch("app.sync.repo_configs", mock_repo_configs), \
         patch("app.sync.sync_logs", mock_sync_logs):
        yield mock_database

@pytest.fixture
def mock_scheduler():
    """Mock the scheduler to prevent real job store interactions."""
    with patch("app.scheduler.scheduler") as mock_sched_orig, \
         patch("app.api.routes.scheduler") as mock_sched_routes:
        
        # Configure both mocks
        mock_sched_orig.running = True
        mock_sched_routes.running = True
        
        yield mock_sched_routes

@pytest.fixture
def client(mock_db, mock_scheduler):
    """Create a TestClient instance."""
    from fastapi.testclient import TestClient
    from app.main import app
    return TestClient(app)

