from app.utils import generate_architecture_id
import hashlib

def test_generate_architecture_id_basic():
    """Test standard ID generation."""
    name = "My Banking App"
    content_hash = "a1b2c3d4e5f6"
    
    # Expected: slugified-name-first8chars
    expected = "my-banking-app-a1b2c3d4"
    result = generate_architecture_id(name, content_hash)
    
    assert result == expected

def test_generate_architecture_id_special_chars():
    """Test ID generation with special characters."""
    name = "User & Auth Service @ v1.0"
    content_hash = "1234567890abcdef"
    
    expected = "user-auth-service-v1-0-12345678"
    result = generate_architecture_id(name, content_hash)
    
    assert result == expected

def test_generate_architecture_id_empty_name():
    """Test fallback when name is empty or only special chars."""
    name = "   "
    content_hash = "abcdef123456"
    
    # Current implementation results in "-{hash}" if slug is empty
    result = generate_architecture_id(name, content_hash)
    assert result == f"-{content_hash[:8]}"

def test_generate_architecture_id_long_hash():
    """Ensure hash is truncated to 8 chars."""
    name = "Test"
    content_hash = "a" * 64
    
    result = generate_architecture_id(name, content_hash)
    assert result == "test-aaaaaaaa"
