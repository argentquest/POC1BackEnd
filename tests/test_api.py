from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
import pytest

def test_health_check(client, mock_db):
    """Test the health check endpoint."""
    # Scheduler is already mocked by fixture 'client' -> 'mock_scheduler'
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"

def test_list_architectures(client, mock_db):
    """Test listing architectures."""
    # Mock finding docs
    # Motor find() is synchronous, returns a cursor. Cursor methods are async.
    mock_cursor = AsyncMock()
    mock_cursor.to_list.return_value = [
        {"_id": "1", "name": "App 1", "version": 1}
    ]
    
    # Use MagicMock for find() so it doesn't need await
    from unittest.mock import MagicMock
    mock_db.architectures.find = MagicMock(return_value=mock_cursor)

    response = client.get("/api/architectures")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "App 1"

def test_get_architecture_found(client, mock_db):
    """Test fetching a single architecture."""
    mock_db.architectures.find_one.return_value = {
        "_id": "arch-1", "name": "Arch 1"
    }
    
    response = client.get("/api/architectures/arch-1")
    assert response.status_code == 200
    assert response.json()["name"] == "Arch 1"

def test_get_architecture_not_found(client, mock_db):
    """Test fetching a non-existent architecture."""
    mock_db.architectures.find_one.return_value = None
    
    response = client.get("/api/architectures/missing")
    assert response.status_code == 404

def test_upload_raw_yaml(client, mock_db):
    """Test uploading raw YAML content."""
    yaml_content = "architecture:\n  name: Test App"
    
    # Mock ArchitectureService validate & upsert
    with patch("app.services.architecture.ArchitectureService.validate_content", return_value=(True, [])) as mock_validate, \
         patch("app.services.architecture.ArchitectureService.upsert_architecture") as mock_upsert:
        
        mock_upsert.return_value = {"created": True, "message": "Success"}
        
        response = client.post(
            "/api/architectures/uploadyaml",
            content=yaml_content,
            headers={"Content-Type": "text/plain"}
        )
        
        assert response.status_code == 200
        assert response.json()["created"] is True
        mock_validate.assert_called_once()
        mock_upsert.assert_called_once()
