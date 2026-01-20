"""
GitHub Synchronization Module.

This module handles the core logic for syncing architecture definitions from
GitHub to the local MongoDB instance. It fetches approved Pull Requests,
parses the YAML content, and coordinates with the ArchitectureService to
upsert the data.

Supports multiple repositories with individual configurations stored in MongoDB.
"""

import logging
import asyncio
import yaml
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime, timezone
from github import Github, GithubException
from app.config import settings
from app.services.architecture import ArchitectureService
from app.database import db, processed_prs, repo_configs, sync_logs

logger = logging.getLogger("archsync.sync")
executor = ThreadPoolExecutor(max_workers=3)


def compute_review_status(pr) -> str:
    """
    Compute aggregated review status from all PR reviews.

    Priority order (highest wins):
    1. CHANGES_REQUESTED - blocks merge
    2. APPROVED - allows merge
    3. COMMENTED - informational
    4. DISMISSED - was approved but dismissed
    5. PENDING - no reviews yet

    Args:
        pr: PyGithub PullRequest object

    Returns:
        str: One of APPROVED, CHANGES_REQUESTED, COMMENTED, DISMISSED, PENDING
    """
    reviews = list(pr.get_reviews())

    if not reviews:
        return "PENDING"

    # Get latest review per reviewer (GitHub allows multiple reviews per user)
    latest_by_user: Dict[str, Any] = {}
    for review in reviews:
        user_login = review.user.login
        # Keep only the latest review per user
        if user_login not in latest_by_user or review.submitted_at > latest_by_user[user_login].submitted_at:
            latest_by_user[user_login] = review

    # Determine aggregate status based on latest reviews
    statuses = [r.state for r in latest_by_user.values()]

    # Priority-based aggregation
    if "CHANGES_REQUESTED" in statuses:
        return "CHANGES_REQUESTED"
    if "APPROVED" in statuses:
        return "APPROVED"
    if "COMMENTED" in statuses:
        return "COMMENTED"
    if "DISMISSED" in statuses:
        return "DISMISSED"

    return "PENDING"


def detect_pr_changes(
    stored_pr: Optional[Dict[str, Any]],
    current_state: str,
    current_is_merged: bool,
    current_review_status: str,
    current_head_sha: str
) -> Tuple[bool, List[str]]:
    """
    Detect if any tracked PR field has changed.

    Args:
        stored_pr: The stored ProcessedPR document from MongoDB (or None if new)
        current_state: Current PR state from GitHub ("open" or "closed")
        current_is_merged: Whether PR is currently merged
        current_review_status: Current aggregated review status
        current_head_sha: Current HEAD commit SHA

    Returns:
        Tuple of (has_changes: bool, change_reasons: List[str])
    """
    if stored_pr is None:
        return True, ["new_pr"]

    changes = []

    # Check state change
    if stored_pr.get("pr_state") != current_state:
        changes.append(f"state:{stored_pr.get('pr_state')}->{current_state}")

    # Check merged status change
    if stored_pr.get("is_merged", False) != current_is_merged:
        changes.append(f"merged:{stored_pr.get('is_merged', False)}->{current_is_merged}")

    # Check review status change
    if stored_pr.get("review_status") != current_review_status:
        changes.append(f"review:{stored_pr.get('review_status')}->{current_review_status}")

    # Check HEAD SHA change (new commits)
    if stored_pr.get("head_sha") != current_head_sha:
        changes.append("head_sha_changed")

    return len(changes) > 0, changes


def fetch_from_repo(
    repo_config: Dict[str, Any],
    stored_prs: Dict[int, Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Synchronous function to interact with GitHub API via PyGitHub for a specific repo.

    Args:
        repo_config: Repository configuration from MongoDB
        stored_prs: Dict mapping pr_number -> stored ProcessedPR document

    Returns:
        List[Dict]: Items to process
    """
    token = repo_config.get("github_token")
    repo_name = repo_config.get("repo_url")
    branch = repo_config.get("branch", "main")
    path_filter = repo_config.get("path_filter")
    max_closed_prs = repo_config.get("max_closed_prs", 50)

    if not token or not repo_name:
        logger.warning(f"Missing token or repo_url in config: {repo_config.get('_id')}")
        return []

    results = []

    try:
        g = Github(token)
        repo = g.get_repo(repo_name)

        # Fetch BOTH open and closed PRs (recently updated)
        for state in ['open', 'closed']:
            pulls = repo.get_pulls(state=state, sort='updated', direction='desc')

            logger.info(f"Scanning {state} PRs in {repo_name}...")

            for idx, pr in enumerate(pulls):
                # Limit closed PRs to avoid scanning entire history
                if state == 'closed' and idx >= max_closed_prs:
                    break

                # Compute current PR metadata
                current_state = pr.state
                current_is_merged = pr.merged
                current_head_sha = pr.head.sha
                current_review_status = compute_review_status(pr)

                # Get stored data for this PR
                stored_pr = stored_prs.get(pr.number)

                # Detect changes
                has_changes, change_reasons = detect_pr_changes(
                    stored_pr,
                    current_state,
                    current_is_merged,
                    current_review_status,
                    current_head_sha
                )

                if not has_changes:
                    logger.debug(f"PR #{pr.number}: No changes detected. Skipping.")
                    continue

                logger.info(f"PR #{pr.number}: Changes detected: {change_reasons}")

                # Fetch YAML files for PRs with changes
                files = pr.get_files()
                pr_has_arch = False

                for file in files:
                    # Apply path filter if configured
                    if path_filter and not file.filename.startswith(path_filter):
                        continue

                    if file.filename.endswith(('.yaml', '.yml')):
                        try:
                            content_file = repo.get_contents(file.filename, ref=pr.head.sha)
                            decoded_content = content_file.decoded_content.decode('utf-8')
                            data = yaml.safe_load(decoded_content)

                            if isinstance(data, dict) and 'architecture' in data:
                                results.append({
                                    "content": data,
                                    "pr_number": pr.number,
                                    "pr_title": pr.title,
                                    "repo_name": repo_name,
                                    "filename": file.filename,
                                    "yaml_content": decoded_content,
                                    "current_state": current_state,
                                    "current_is_merged": current_is_merged,
                                    "current_review_status": current_review_status,
                                    "current_head_sha": current_head_sha,
                                    "change_reasons": change_reasons,
                                    "merged_at": pr.merged_at,
                                    "source_user": pr.user.login if pr.user else None
                                })
                                pr_has_arch = True
                                logger.info(f"Fetched valid architecture from {file.filename}")
                            else:
                                logger.debug(f"Skipping {file.filename}: Not an architecture file")

                        except Exception as e:
                            logger.error(f"Error fetching/parsing {file.filename} in PR #{pr.number}: {e}")

                # If no architecture files but state changed, still track the PR
                if not pr_has_arch:
                    results.append({
                        "content": None,
                        "pr_number": pr.number,
                        "pr_title": pr.title,
                        "repo_name": repo_name,
                        "filename": None,
                        "current_state": current_state,
                        "current_is_merged": current_is_merged,
                        "current_review_status": current_review_status,
                        "current_head_sha": current_head_sha,
                        "change_reasons": change_reasons,
                        "merged_at": pr.merged_at,
                        "source_user": pr.user.login if pr.user else None
                    })

    except GithubException as ge:
        logger.error(f"GitHub API Error for {repo_name}: {ge}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error during GitHub sync for {repo_name}: {e}")
        raise

    return results


async def create_sync_log(repo_id: str, repo_url: str) -> str:
    """Create a new sync log entry and return its ID."""
    log_id = str(uuid.uuid4())[:8]
    await sync_logs.insert_one({
        "_id": log_id,
        "repo_id": repo_id,
        "repo_url": repo_url,
        "status": "running",
        "started_at": datetime.now(timezone.utc),
        "completed_at": None,
        "duration_seconds": None,
        "stats": {},
        "error_message": None
    })
    return log_id


async def update_sync_log(
    log_id: str,
    status: str,
    stats: Dict[str, Any],
    error_message: Optional[str] = None
):
    """Update sync log with results."""
    started_doc = await sync_logs.find_one({"_id": log_id})
    started_at = started_doc.get("started_at") if started_doc else datetime.now(timezone.utc)
    completed_at = datetime.now(timezone.utc)

    if isinstance(started_at, str):
        try:
            started_at = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
        except ValueError:
            started_at = datetime.now(timezone.utc)

    if started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=timezone.utc)
    duration = (completed_at - started_at).total_seconds()

    await sync_logs.update_one(
        {"_id": log_id},
        {
            "$set": {
                "status": status,
                "completed_at": completed_at,
                "duration_seconds": duration,
                "stats": stats,
                "error_message": error_message
            }
        }
    )


async def sync_single_repo(repo_config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sync architectures from a single repository.

    Args:
        repo_config: Repository configuration document from MongoDB

    Returns:
        dict: Sync result with status and stats
    """
    repo_id = repo_config.get("_id")
    repo_url = repo_config.get("repo_url")

    logger.info(f"Starting sync for repository: {repo_url}")

    # Create sync log entry
    log_id = await create_sync_log(repo_id, repo_url)

    try:
        # Get stored PRs for this repo
        cursor = processed_prs.find({"repo_name": repo_url})
        stored_prs: Dict[int, Dict[str, Any]] = {}
        async for doc in cursor:
            stored_prs[doc["_id"]] = doc

        loop = asyncio.get_running_loop()

        # Fetch from GitHub
        candidates = await loop.run_in_executor(
            executor, fetch_from_repo, repo_config, stored_prs
        )

        # Process candidates
        stats = {
            "processed": 0,
            "imported": 0,
            "tracking_only": 0,
            "skipped": 0,
            "errors": 0,
            "change_reasons": []
        }

        for item in candidates:
            try:
                pr_number = item["pr_number"]
                has_content = item["content"] is not None

                stats["change_reasons"].extend(item["change_reasons"])

                if has_content:
                    arch_content = item["content"]
                    is_valid, errors = await ArchitectureService.validate_content(arch_content)

                    if not is_valid:
                        logger.warning(f"Validation failed for PR #{pr_number}: {errors}")
                        stats["errors"] += 1
                    else:
                        result = await ArchitectureService.upsert_architecture(
                            arch_content,
                            source_pr=pr_number,
                            source_repo=repo_url,
                            source_user=item.get("source_user"),
                            yaml_content=item.get("yaml_content"),
                            source_filename=item.get("filename")
                        )
                        if result.get("created"):
                            stats["imported"] += 1
                        else:
                            stats["skipped"] += 1
                else:
                    stats["tracking_only"] += 1

                # Update PR tracking
                await processed_prs.update_one(
                    {"_id": pr_number},
                    {
                        "$set": {
                            "repo_name": item["repo_name"],
                            "pr_title": item["pr_title"],
                            "pr_state": item["current_state"],
                            "is_merged": item["current_is_merged"],
                            "review_status": item["current_review_status"],
                            "head_sha": item["current_head_sha"],
                            "merged_at": item.get("merged_at"),
                            "processed_at": datetime.now(timezone.utc)
                        }
                    },
                    upsert=True
                )

                stats["processed"] += 1

            except Exception as e:
                logger.error(f"Error processing PR #{item.get('pr_number')}: {e}")
                stats["errors"] += 1

        # Update repo last_synced_at
        await repo_configs.update_one(
            {"_id": repo_id},
            {"$set": {"last_synced_at": datetime.now(timezone.utc)}}
        )

        # Determine final status
        if stats["errors"] > 0 and stats["imported"] > 0:
            status = "partial"
        elif stats["errors"] > 0:
            status = "error"
        else:
            status = "success"

        # Update sync log
        await update_sync_log(log_id, status, stats)

        logger.info(f"Sync completed for {repo_url}. Stats: {stats}")

        return {
            "status": status,
            "log_id": log_id,
            "stats": stats
        }

    except Exception as e:
        error_msg = str(e)
        logger.error(f"Sync failed for {repo_url}: {error_msg}")
        await update_sync_log(log_id, "error", {}, error_msg)
        return {
            "status": "error",
            "log_id": log_id,
            "message": error_msg
        }


async def sync_all_repos() -> Dict[str, Any]:
    """
    Sync all enabled repositories.

    Returns:
        dict: Summary of all sync operations
    """
    logger.info("Starting sync for all enabled repositories...")

    # Get all enabled repos
    repos = await repo_configs.find({"enabled": True}).to_list(100)

    if not repos:
        logger.info("No enabled repositories configured. Skipping sync.")
        return {"status": "skipped", "message": "No enabled repositories"}

    results = []
    total_imported = 0
    total_errors = 0

    for repo in repos:
        result = await sync_single_repo(repo)
        results.append({
            "repo_id": repo["_id"],
            "repo_url": repo["repo_url"],
            **result
        })

        if result.get("stats"):
            total_imported += result["stats"].get("imported", 0)
            total_errors += result["stats"].get("errors", 0)

    return {
        "status": "success",
        "repos_synced": len(repos),
        "total_imported": total_imported,
        "total_errors": total_errors,
        "results": results
    }


# Legacy function for backward compatibility with existing scheduler
async def sync_github_architectures():
    """
    Core sync function - now syncs all configured repos.

    If no repos are configured in MongoDB, falls back to env var config.
    """
    # Check if any repos are configured in MongoDB
    repo_count = await repo_configs.count_documents({})

    if repo_count > 0:
        # Use new multi-repo sync
        return await sync_all_repos()
    else:
        # Fall back to legacy env var config
        logger.info("No repos configured in DB, using legacy env var config...")
        return await _legacy_sync()


async def _legacy_sync():
    """Legacy sync using environment variables (for backward compatibility)."""
    token = settings.GITHUB_TOKEN
    repo_name = settings.GITHUB_REPO

    if not token or not repo_name:
        logger.warning("GITHUB_TOKEN or GITHUB_REPO not set. Skipping sync.")
        return {"status": "skipped", "message": "GitHub credentials not configured"}

    # Create a temporary repo config from env vars
    repo_config = {
        "_id": "legacy",
        "repo_url": repo_name,
        "github_token": token,
        "branch": "main",
        "path_filter": None,
        "max_closed_prs": settings.MAX_CLOSED_PRS,
        "enabled": True
    }

    return await sync_single_repo(repo_config)
