import pytest
from unittest.mock import AsyncMock, patch
from app.services.architecture import ArchitectureService

@pytest.mark.asyncio
async def test_validate_content_no_schema(mock_db):
    """Test validation fails gracefully when schema is missing."""
    # Mock Path.exists to return False
    with patch("pathlib.Path.exists", return_value=False):
        valid, errors = await ArchitectureService.validate_content({"test": "data"})
        assert valid is False
        assert "Schema file not found" in errors[0]

@pytest.mark.asyncio
async def test_upsert_architecture_new(mock_db):
    """Test creating a new architecture."""
    # Data
    content = {
        "architecture": {
            "name": "New Service"
        }
    }
    
    # Mocks
    mock_db.architectures.find_one.side_effect = [
        None,  # No exact duplicate by ID
        None   # No existing name for versioning
    ]
    
    result = await ArchitectureService.upsert_architecture(content)
    
    assert result["created"] is True
    assert result["status"] == "created"
    assert result["architecture"]["version"] == 1
    # Verify DB insert called
    mock_db.architectures.insert_one.assert_called_once()

@pytest.mark.asyncio
async def test_upsert_architecture_duplicate(mock_db):
    """Test idempotency: no action if content is identical."""
    content = {"architecture": {"name": "Existing Service"}}
    
    mock_db.architectures.find_one.side_effect = [
        {"_id": "existing-id", "name": "Existing Service"} # Found existing by ID
    ]
    
    result = await ArchitectureService.upsert_architecture(content)
    
    assert result["created"] is False
    assert result["status"] == "skipped"
    mock_db.architectures.insert_one.assert_not_called()

@pytest.mark.asyncio
async def test_upsert_architecture_new_version(mock_db):
    """Test version increment logic."""
    content = {"architecture": {"name": "Existing Service"}}
    
    # Mock return values for find_one calls in sequence:
    # 1. By ID -> None (content changed, so hash changed, new ID)
    # 2. By Name -> Existing Doc (v1)
    mock_db.architectures.find_one.side_effect = [
        None,
        {"name": "Existing Service", "version": 1}
    ]
    
    result = await ArchitectureService.upsert_architecture(content)
    
    assert result["created"] is True
    assert result["architecture"]["version"] == 2
    mock_db.architectures.insert_one.assert_called_once()
