"""
Utility functions for the application.

This module contains helper functions used across different parts of the backend,
such as ID generation and common string manipulation tasks.
"""

import re

def generate_architecture_id(arch_name: str, content_hash: str) -> str:
    """
    Generate a unique MongoDB ID for an architecture.

    Format: {slug}-{short-hash}
    Example: digital-banking-platform-a1b2c3d4

    This ensures:
    - Human-readable IDs
    - Guaranteed uniqueness (via content hash)
    - Reproducible (same content = same ID)
    """

    # Create a slug from the name
    slug = arch_name.lower()
    slug = re.sub(r'[^a-z0-9]+', '-', slug)  # Replace non-alphanumeric with dashes
    slug = slug.strip('-')  # Remove leading/trailing dashes
    slug = re.sub(r'-+', '-', slug)  # Collapse multiple dashes

    # Take first 8 characters of the SHA hash for uniqueness
    short_hash = content_hash[:8]

    return f"{slug}-{short_hash}"
