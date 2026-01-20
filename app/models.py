"""
Data models for the application.

This module defines Pydantic models used for data validation, serialization,
and database interaction. It includes models for Architecture documents,
Task logs, and Processed PR tracking.
"""

from enum import Enum
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone


class PRState(str, Enum):
    """GitHub PR states."""
    OPEN = "open"
    CLOSED = "closed"


class ReviewStatus(str, Enum):
    """
    Aggregated review status for a PR.
    Computed from all reviews - takes the most significant status.
    """
    APPROVED = "APPROVED"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    COMMENTED = "COMMENTED"
    PENDING = "PENDING"
    DISMISSED = "DISMISSED"

class ArchitectureFile(BaseModel):
    """
    Represents an Architecture Definition file stored in MongoDB.
    
    Attributes:
        id (str): Unique identifier ({slug}-{hash}).
        name (str): Human-readable name of the architecture.
        content (dict): The parsed YAML content.
        sha (str): SHA-256 hash of the content for versioning.
        version (int): Version number.
        status (str): Validation status (e.g., "draft", "validated").
        last_updated (datetime): Timestamp of the last update.
    """
    id: str = Field(..., alias="_id")
    name: str
    content: Dict[str, Any]
    sha: str
    version: int = 1
    status: str = "draft"
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source_pr: Optional[int] = None
    source_repo: Optional[str] = None
    source_user: Optional[str] = None
    yaml_content: Optional[str] = None
    source_filename: Optional[str] = None

    class Config:
        populate_by_name = True

class TaskLog(BaseModel):
    """
    Represents a log entry for a background task (e.g., sync job).
    """
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    level: str
    message: str
    source: str

class ProcessedPR(BaseModel):
    """
    Tracks GitHub Pull Requests with full state for change detection.

    Attributes:
        pr_number (int): The GitHub PR number (used as _id).
        repo_name (str): Repository name (owner/repo).
        pr_title (str): Title of the PR for reference.
        pr_state (PRState): Current state of the PR (open/closed).
        is_merged (bool): Whether the PR has been merged.
        review_status (ReviewStatus): Aggregated review status.
        head_sha (str): SHA of the HEAD commit for change detection.
        merged_at (datetime, optional): When the PR was merged.
        processed_at (datetime): When this system last processed the PR.
    """
    pr_number: int = Field(..., alias="_id")
    repo_name: str
    pr_title: str
    pr_state: PRState = PRState.OPEN
    is_merged: bool = False
    review_status: ReviewStatus = ReviewStatus.PENDING
    head_sha: str = ""
    merged_at: Optional[datetime] = None
    processed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        populate_by_name = True
        use_enum_values = True


class SyncStatus(str, Enum):
    """Status of a sync operation."""
    SUCCESS = "success"
    PARTIAL = "partial"
    ERROR = "error"
    RUNNING = "running"


class RepoConfig(BaseModel):
    """
    Configuration for a GitHub repository to sync from.

    Stored in MongoDB 'repo_configs' collection.

    Attributes:
        id (str): Unique identifier (slugified repo name).
        repo_url (str): Repository in 'owner/repo' format.
        github_token (str): Personal Access Token for this repo.
        branch (str): Branch to sync from (default: main).
        push_branch (str, optional): Branch to push changes to (defaults to branch if not set).
        path_filter (str, optional): Path prefix filter for YAML files.
        sync_interval_minutes (int): How often to sync this repo.
        max_closed_prs (int): Max closed PRs to scan per sync.
        enabled (bool): Whether sync is enabled for this repo.
        last_synced_at (datetime, optional): Last successful sync time.
        created_at (datetime): When this config was created.
        updated_at (datetime): When this config was last updated.
    """
    id: str = Field(..., alias="_id")
    repo_url: str
    github_token: str
    branch: str = "main"
    push_branch: Optional[str] = None
    path_filter: Optional[str] = None
    sync_interval_minutes: int = 5
    max_closed_prs: int = 50
    enabled: bool = True
    last_synced_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Config:
        populate_by_name = True


class RepoConfigCreate(BaseModel):
    """Request model for creating a new repo config."""
    repo_url: str
    github_token: str
    branch: str = "main"
    push_branch: Optional[str] = None
    path_filter: Optional[str] = None
    sync_interval_minutes: int = 5
    max_closed_prs: int = 50
    enabled: bool = True


class RepoConfigUpdate(BaseModel):
    """Request model for updating a repo config."""
    repo_url: Optional[str] = None
    github_token: Optional[str] = None
    branch: Optional[str] = None
    push_branch: Optional[str] = None
    path_filter: Optional[str] = None
    sync_interval_minutes: Optional[int] = None
    max_closed_prs: Optional[int] = None
    enabled: Optional[bool] = None


class SyncLog(BaseModel):
    """
    Log entry for a repository sync operation.

    Stored in MongoDB 'sync_logs' collection.

    Attributes:
        id (str): Unique identifier (auto-generated).
        repo_id (str): Reference to RepoConfig._id.
        repo_url (str): Repository URL for quick reference.
        status (SyncStatus): Status of the sync operation.
        started_at (datetime): When sync started.
        completed_at (datetime, optional): When sync completed.
        duration_seconds (float, optional): How long the sync took.
        stats (dict): Sync statistics (PRs processed, imported, etc.).
        error_message (str, optional): Error details if failed.
    """
    id: str = Field(..., alias="_id")
    repo_id: str
    repo_url: str
    status: SyncStatus = SyncStatus.RUNNING
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    stats: Dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None

    class Config:
        populate_by_name = True
        use_enum_values = True
