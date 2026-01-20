from app.models import ArchitectureFile, TaskLog, ProcessedPR
from datetime import datetime
import pytest
from pydantic import ValidationError

def test_architecture_file_valid():
    """Test valid ArchitectureFile creation."""
    data = {
        "_id": "test-arch-v1",
        "name": "Test Arch",
        "content": {"architecture": {"name": "Test Arch"}},
        "sha": "a1b2",
        "version": 1,
        "status": "validated",
        "last_updated": datetime.utcnow().isoformat()
    }
    model = ArchitectureFile(**data)
    assert model.name == "Test Arch"
    assert model.version == 1

def test_architecture_file_invalid_version():
    """Test validation error for invalid version type."""
    data = {
        "_id": "test",
        "name": "test",
        "content": {},
        "sha": "a",
        "version": "not-a-number",  # Error
        "status": "validated",
        "last_updated": datetime.utcnow().isoformat()
    }
    with pytest.raises(ValidationError):
        ArchitectureFile(**data)

def test_processed_pr_creation():
    """Test ProcessedPR model."""
    data = {
        "_id": 123,
        "repo_name": "owner/repo",
        "pr_title": "Update Arch",
        "processed_at": datetime.utcnow()
    }
    model = ProcessedPR(**data)
    assert model.pr_number == 123
    assert model.repo_name == "owner/repo"
