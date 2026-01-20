"""
Configuration module for the ArchSync Manager application.

This module loads environment variables and defines the application settings
using a simple class-based approach. It relies on `python-dotenv` to load
settings from a `.env` file during development.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load .env file explicitly to ensure variables are available
# irrespective of how the application is launched (VS Code, terminal, etc.)
load_dotenv()


class ConfigurationError(Exception):
    """Raised when required configuration is missing or invalid."""
    pass


def validate_required_env_vars():
    """
    Validate that all required environment variables are set.

    Note: GITHUB_TOKEN and GITHUB_REPO are now optional since repositories
    can be configured via MongoDB. They are only required for legacy mode
    (when no repos are configured in the database).

    Raises:
        ConfigurationError: If required environment variables are missing.
    """
    errors = []
    warnings = []

    # GitHub credentials are now optional (repos managed in MongoDB)
    github_token = os.getenv("GITHUB_TOKEN")
    github_repo = os.getenv("GITHUB_REPO")

    if not github_token or not github_repo:
        warnings.append(
            "GITHUB_TOKEN/GITHUB_REPO not set. "
            "Configure repositories via the API or UI instead."
        )
    elif "/" not in github_repo:
        errors.append(f"GITHUB_REPO must be in 'owner/repo' format, got: {github_repo}")

    # Validate MongoDB URL format (basic check)
    mongo_url = os.getenv("MONGO_URL", "mongodb://localhost:27017")
    if not mongo_url.startswith(("mongodb://", "mongodb+srv://")):
        errors.append(f"MONGO_URL must start with 'mongodb://' or 'mongodb+srv://', got: {mongo_url}")

    # Print warnings (non-fatal)
    for warning in warnings:
        print(f"[WARNING] {warning}", file=sys.stderr)

    if errors:
        error_msg = "Configuration validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
        raise ConfigurationError(error_msg)


class Settings:
    """
    Application configuration settings.

    Attributes:
        MONGO_URL (str): Connection string for MongoDB. Defaults to localhost.
        DB_NAME (str): Name of the MongoDB database.
        GITHUB_TOKEN (str): GitHub Personal Access Token for API access.
        GITHUB_REPO (str): Target repository in 'owner/repo' format.
        WEB_UI_URL (str): URL of the frontend application (for CORS).
        API_URL (str): Public URL of this backend API.
        SAMPLES_DIR (str): Path to the directory containing local sample architectures.
        MAX_CLOSED_PRS (int): Maximum number of closed PRs to scan during sync.
        SYNC_INTERVAL_MINUTES (int): Interval between automatic GitHub syncs.
    """
    MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
    DB_NAME = os.getenv("DB_NAME", "archsync_db")
    GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
    GITHUB_REPO = os.getenv("GITHUB_REPO")
    WEB_UI_URL = os.getenv("WEB_UI_URL", "http://localhost:5173")
    API_URL = os.getenv("API_URL", "http://localhost:8003")

    # Configurable limits
    MAX_CLOSED_PRS = int(os.getenv("MAX_CLOSED_PRS", "50"))
    SYNC_INTERVAL_MINUTES = int(os.getenv("SYNC_INTERVAL_MINUTES", "5"))

    # Calculate absolute path to samples directory relative to this file
    # config.py is in backend/app/, so parent.parent.parent is the root
    SAMPLES_DIR = os.getenv("SAMPLES_DIR", str(Path(__file__).parent.parent.parent / "samples"))


# Validate configuration at import time (fail fast)
try:
    validate_required_env_vars()
except ConfigurationError as e:
    print(f"\n{'='*60}", file=sys.stderr)
    print("STARTUP ERROR: Configuration validation failed", file=sys.stderr)
    print('='*60, file=sys.stderr)
    print(str(e), file=sys.stderr)
    print(f"{'='*60}\n", file=sys.stderr)
    print("Please check your .env file and ensure all required variables are set.", file=sys.stderr)
    print("See .env.example for reference.\n", file=sys.stderr)
    sys.exit(1)

settings = Settings()

