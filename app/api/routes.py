"""
API Routes Module.

This module defines the REST API endpoints for the application, including:
- Architecture management (CRUD, list, versioning)
- Dashboard statistics
- System health checks
- GitHub sync triggering
- File conversion and upload
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Request, Body, Query
from fastapi.responses import StreamingResponse, PlainTextResponse
from app.api.sse import sse_manager
from app.sync import sync_github_architectures
from app.database import db, architectures, processed_prs, repo_configs, sync_logs
from app.scheduler import scheduler
from app.services import ArchitectureConverter
from app.services.architecture import ArchitectureService
from app.services.github_export import push_yaml_to_repo
from app.services.markdown_generator import architecture_to_markdown
from app.utils import generate_architecture_id
from app.config import settings
from pathlib import Path
from typing import Optional
from pydantic import BaseModel
from datetime import datetime, timezone
import logging
import yaml
import hashlib

router = APIRouter()
logger = logging.getLogger("archsync.api")


class ConvertRequest(BaseModel):
    samples_dir: Optional[str] = None


class ArchitectureUpdate(BaseModel):
    content: dict


class YAMLUpload(BaseModel):
    yaml_content: str


@router.post("/sync/trigger", tags=["System"])
async def trigger_sync(background_tasks: BackgroundTasks):
    """
    Trigger a manual sync.
    """
    # background_tasks.add_task(sync_github_architectures) # Or await?
    # For loopback, we usually await or background. 
    # Since scheduler awaits, maybe we await to return status?
    # But usually trigger is fire-and-forget or long-polling.
    # Let's await for POC simplicity to see errors.
    result = await sync_github_architectures()
    await sse_manager.broadcast("sync_status", result)
    return result

@router.get("/events", tags=["System"])
async def sse_endpoint(request: Request):
    return StreamingResponse(sse_manager.connect(request), media_type="text/event-stream")

@router.get("/architectures", tags=["Architecture"])
async def list_architectures():
    archs = await architectures.find().to_list(100)
    return archs

@router.get("/architectures/{id}", tags=["Architecture"])
async def get_architecture(id: str):
    arch = await architectures.find_one({"_id": id})
    if not arch:
        raise HTTPException(status_code=404, detail="Architecture not found")
    return arch

@router.get("/architectures/latest/all", tags=["Architecture"])
async def list_latest_architectures():
    """
    Get only the latest version of each architecture with version counts.

    Returns a list of the most recent version for each unique architecture name,
    along with the total version count.
    """
    pipeline = [
        # Sort by version descending
        {"$sort": {"name": 1, "version": -1}},
        # Group by name and get latest version
        {
            "$group": {
                "_id": "$name",
                "latestDoc": {"$first": "$$ROOT"},
                "versionCount": {"$sum": 1}
            }
        },
        # Reshape the output
        {
            "$replaceRoot": {
                "newRoot": {
                    "$mergeObjects": [
                        "$latestDoc",
                        {"versionCount": "$versionCount"}
                    ]
                }
            }
        },
        # Sort by last_updated descending
        {"$sort": {"last_updated": -1}}
    ]

    result = await architectures.aggregate(pipeline).to_list(100)
    return result

@router.get("/architectures/versions/{name}", tags=["Architecture"])
async def get_architecture_versions(name: str):
    """
    Get all versions of an architecture by name.

    Returns all versions sorted by version number descending (newest first).
    """
    versions = await architectures.find(
        {"name": name}
    ).sort("version", -1).to_list(100)

    if not versions:
        raise HTTPException(
            status_code=404,
            detail=f"No architecture found with name: {name}"
        )

    return {
        "name": name,
        "versions": versions,
        "total_versions": len(versions)
    }

@router.get("/dashboard/stats", tags=["Dashboard"])
async def get_dashboard_stats():
    """
    Get dashboard statistics.
    """
    total_count = await architectures.count_documents({})
    validated_count = await architectures.count_documents({"status": "validated"})
    draft_count = await architectures.count_documents({"status": "draft"})

    return {
        "total_files": total_count,
        "active_architectures": validated_count,
        "pending_syncs": draft_count
    }


@router.get("/dashboard/pr-stats", tags=["Dashboard"])
async def get_pr_stats():
    """
    Get PR tracking statistics for the dashboard.

    Returns counts grouped by review status and PR state.
    """
    try:
        # Total PRs
        total = await processed_prs.count_documents({})

        # Count by review status
        review_pipeline = [
            {"$group": {"_id": "$review_status", "count": {"$sum": 1}}}
        ]
        review_results = await processed_prs.aggregate(review_pipeline).to_list(10)
        by_review_status = {item["_id"]: item["count"] for item in review_results if item["_id"]}

        # Count by PR state
        state_pipeline = [
            {"$group": {"_id": "$pr_state", "count": {"$sum": 1}}}
        ]
        state_results = await processed_prs.aggregate(state_pipeline).to_list(10)
        by_state = {item["_id"]: item["count"] for item in state_results if item["_id"]}

        # Merged count
        merged = await processed_prs.count_documents({"is_merged": True})

        return {
            "total": total,
            "by_review_status": by_review_status,
            "by_state": by_state,
            "merged": merged
        }
    except Exception as e:
        logger.error(f"Failed to get PR stats: {e}")
        return {
            "total": 0,
            "by_review_status": {},
            "by_state": {},
            "merged": 0
        }


@router.get("/prs", tags=["PR Tracking"])
async def get_all_prs():
    """
    Get all tracked Pull Requests.

    Returns a list of all PRs being tracked, sorted by most recently processed.
    """
    try:
        cursor = processed_prs.find({}).sort("processed_at", -1).limit(100)
        prs = []
        async for doc in cursor:
            # Convert _id to pr_number for frontend
            doc["pr_number"] = doc.pop("_id")
            prs.append(doc)
        return prs
    except Exception as e:
        logger.error(f"Failed to get PRs: {e}")
        return []


@router.get("/prs/{pr_number}", tags=["PR Tracking"])
async def get_pr_by_number(pr_number: int):
    """
    Get a specific PR by its number.
    """
    pr = await processed_prs.find_one({"_id": pr_number})
    if not pr:
        raise HTTPException(status_code=404, detail="PR not found")
    pr["pr_number"] = pr.pop("_id")
    return pr


@router.get("/architectures/{id}/pr-info", tags=["Architecture"])
async def get_architecture_pr_info(id: str):
    """
    Get the PR information for an architecture that was imported from GitHub.

    Returns the PR details if the architecture has a source_pr field,
    or null if it wasn't imported from a PR.
    """
    # Get the architecture to find its source_pr
    arch = await architectures.find_one({"_id": id})
    if not arch:
        raise HTTPException(status_code=404, detail="Architecture not found")

    source_pr = arch.get("source_pr")
    if not source_pr:
        return None  # Architecture wasn't imported from a PR

    # Get the PR info
    pr = await processed_prs.find_one({"_id": source_pr})
    if not pr:
        return None  # PR record not found

    pr["pr_number"] = pr.pop("_id")
    return pr


@router.get("/architectures/{id}/markdown", tags=["Architecture"])
async def get_architecture_markdown(
    id: str,
    download: bool = Query(False, description="Set to true to download as file")
):
    """
    Export an architecture as a user-friendly Markdown document.

    Returns the architecture definition rendered as formatted markdown,
    suitable for documentation or viewing.

    Query params:
    - download: If true, returns with Content-Disposition header for file download
    """
    arch = await architectures.find_one({"_id": id})
    if not arch:
        raise HTTPException(status_code=404, detail="Architecture not found")

    content = arch.get("content", {})
    if not isinstance(content, dict):
        content = {}

    metadata = content.get("metadata", {})
    if not isinstance(metadata, dict):
        metadata = {}

    enriched_metadata = dict(metadata)
    if arch.get("source_repo"):
        enriched_metadata["source_repo"] = arch.get("source_repo")
    if arch.get("source_pr") is not None:
        enriched_metadata["source_pr"] = arch.get("source_pr")
    if arch.get("source_user"):
        enriched_metadata["source_user"] = arch.get("source_user")

    if enriched_metadata != metadata:
        content = {**content, "metadata": enriched_metadata}

    try:
        markdown = architecture_to_markdown(content)
    except Exception as e:
        logger.error(f"Markdown generation failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate markdown: {str(e)}"
        )

    # Return as plain text with markdown content type
    headers = {"Content-Type": "text/markdown; charset=utf-8"}

    if download:
        # Generate filename from architecture name
        arch_name = arch.get("name", "architecture").lower().replace(" ", "-")
        version = arch.get("version", 1)
        filename = f"{arch_name}-v{version}.md"
        headers["Content-Disposition"] = f'attachment; filename="{filename}"'

    return PlainTextResponse(content=markdown, headers=headers)


@router.get("/architectures/{id}/yaml", tags=["Architecture"])
async def get_architecture_yaml(
    id: str,
    download: bool = Query(False, description="Set to true to download as file")
):
    """
    Export an architecture as YAML.

    Returns the architecture definition rendered as YAML.

    Query params:
    - download: If true, returns with Content-Disposition header for file download
    """
    arch = await architectures.find_one({"_id": id})
    if not arch:
        raise HTTPException(status_code=404, detail="Architecture not found")

    yaml_content = arch.get("yaml_content")
    if not yaml_content:
        content = arch.get("content", {})
        if not isinstance(content, dict):
            content = {}
        yaml_content = yaml.safe_dump(content, sort_keys=False)

    headers = {"Content-Type": "text/yaml; charset=utf-8"}

    if download:
        arch_name = arch.get("name", "architecture").lower().replace(" ", "-")
        version = arch.get("version", 1)
        filename = f"{arch_name}-v{version}.yaml"
        headers["Content-Disposition"] = f'attachment; filename="{filename}"'

    return PlainTextResponse(content=yaml_content, headers=headers)


@router.get("/health", tags=["System"])
async def health_check():
    """
    Health check endpoint to verify service status.
    """
    health_status = {
        "status": "healthy",
        "database": "unknown",
        "scheduler": "unknown"
    }

    # Check database connectivity
    try:
        await db.command("ping")
        health_status["database"] = "connected"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        health_status["database"] = "disconnected"
        health_status["status"] = "unhealthy"

    # Check scheduler status
    try:
        health_status["scheduler"] = "running" if scheduler.running else "stopped"
        if not scheduler.running:
            health_status["status"] = "degraded"
    except Exception as e:
        logger.error(f"Scheduler health check failed: {e}")
        health_status["scheduler"] = "error"
        health_status["status"] = "unhealthy"

    return health_status


@router.post("/convert/samples", tags=["Conversion"])
async def convert_samples(request: ConvertRequest):
    """
    Convert YAML sample files to JSON format.

    Accepts an optional samples_dir path. If not provided, uses the SAMPLES_DIR from environment.
    Returns the number of files scanned and converted.
    """
    try:
        # Determine samples directory
        samples_dir = Path(request.samples_dir) if request.samples_dir else Path(settings.SAMPLES_DIR)

        # Validate samples directory exists
        if not samples_dir.exists():
            raise HTTPException(
                status_code=400,
                detail=f"Samples directory does not exist: {samples_dir}"
            )

        # Set up paths
        schema_path = Path(settings.SAMPLES_DIR).parent / "schema" / "architecture-schema.json"
        output_dir = samples_dir / "json"

        # Validate schema exists
        if not schema_path.exists():
            raise HTTPException(
                status_code=500,
                detail=f"Schema file not found: {schema_path}"
            )

        # Initialize converter
        converter = ArchitectureConverter(
            schema_path=schema_path,
            samples_dir=samples_dir,
            output_dir=output_dir
        )

        # Load schema
        if not converter.load_schema():
            raise HTTPException(
                status_code=500,
                detail="Failed to load schema file"
            )

        # Process all files (verbose=False, dry_run=False)
        converter.process_all(verbose=False, dry_run=False)

        # Return statistics
        return {
            "success": True,
            "samples_dir": str(samples_dir),
            "output_dir": str(output_dir),
            "files_scanned": converter.stats['total'],
            "files_converted": converter.stats['converted'],
            "files_validated": converter.stats['validated'],
            "files_failed": converter.stats['failed']
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Conversion failed: {e}")
        raise HTTPException(status_code=500, detail=f"Conversion failed: {str(e)}")


@router.post("/architectures/{id}/validate", tags=["Architecture"])
async def validate_architecture(id: str, update: ArchitectureUpdate):
    """
    Validate an architecture document against the JSON schema.

    Returns validation result with any errors found.
    """
    try:
        # Load schema
        schema_path = Path(settings.SAMPLES_DIR).parent / "schema" / "architecture-schema.json"

        if not schema_path.exists():
            raise HTTPException(
                status_code=500,
                detail=f"Schema file not found: {schema_path}"
            )

        # Initialize converter just to use its validation logic
        converter = ArchitectureConverter(
            schema_path=schema_path,
            samples_dir=Path(settings.SAMPLES_DIR),
            output_dir=Path(settings.SAMPLES_DIR) / "json"
        )

        # Load schema
        if not converter.load_schema():
            raise HTTPException(
                status_code=500,
                detail="Failed to load schema file"
            )

        # Validate the content
        is_valid, errors = converter.validate_architecture(update.content)

        return {
            "valid": is_valid,
            "errors": errors if not is_valid else []
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Validation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Validation failed: {str(e)}")


@router.put("/architectures/{id}", tags=["Architecture"])
async def update_architecture(
    id: str,
    update: ArchitectureUpdate,
    push_to_repo: bool = Query(False, description="Push YAML update to GitHub using repo config"),
    commit_message: Optional[str] = Query(None, description="Custom commit message for GitHub push"),
    target_branch: Optional[str] = Query(None, description="Target branch for GitHub push (overrides repo config)")
):
    """
    Update an architecture document in MongoDB by creating a NEW document.

    Creates a new document with incremented version. The old version remains in the database.
    Returns the newly created document.
    """
    try:
        # Check if architecture exists
        existing = await architectures.find_one({"_id": id})
        if not existing:
            raise HTTPException(status_code=404, detail="Architecture not found")

        # Validate before saving
        schema_path = Path(settings.SAMPLES_DIR).parent / "schema" / "architecture-schema.json"
        if schema_path.exists():
            converter = ArchitectureConverter(
                schema_path=schema_path,
                samples_dir=Path(settings.SAMPLES_DIR),
                output_dir=Path(settings.SAMPLES_DIR) / "json"
            )

            if converter.load_schema():
                is_valid, errors = converter.validate_architecture(update.content)
                if not is_valid:
                    raise HTTPException(
                        status_code=400,
                        detail={"message": "Validation failed", "errors": errors}
                    )

        # Get architecture name from content
        arch_name = update.content.get('architecture', {}).get('name')
        if not arch_name:
            # Fallback to existing name
            arch_name = existing.get("name")

        # Generate new SHA hash from updated content
        content_str = yaml.dump(update.content, sort_keys=True)
        new_sha = hashlib.sha256(content_str.encode()).hexdigest()
        yaml_content = yaml.safe_dump(update.content, sort_keys=False)

        # Generate new unique ID
        new_id = generate_architecture_id(arch_name, new_sha)

        # Check if this exact content already exists
        duplicate = await architectures.find_one({"_id": new_id})
        if duplicate:
            # Exact same content already exists
            return {
                "message": "This exact content already exists",
                "architecture": duplicate,
                "created": False
            }

        # Find latest version for this architecture name
        latest_version_doc = await architectures.find_one(
            {"name": arch_name},
            sort=[("version", -1)]
        )

        new_version = (latest_version_doc.get("version", 0) + 1) if latest_version_doc else 1

        # Create NEW document with incremented version
        new_doc = {
            "_id": new_id,  # New ID based on new content hash
            "name": arch_name,
            "content": update.content,
            "sha": new_sha,
            "version": new_version,
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "status": "validated",
            "yaml_content": yaml_content
        }

        for field in ("source_pr", "source_repo", "source_user", "source_filename"):
            if existing.get(field) is not None:
                new_doc[field] = existing.get(field)

        # Insert as new document
        await architectures.insert_one(new_doc)

        if push_to_repo:
            source_repo = new_doc.get("source_repo")
            source_filename = new_doc.get("source_filename")
            if not source_repo or not source_filename:
                raise HTTPException(
                    status_code=400,
                    detail="Missing source_repo or source_filename for GitHub push"
                )

            repo_config = await repo_configs.find_one({"repo_url": source_repo})
            if not repo_config or not repo_config.get("github_token"):
                raise HTTPException(
                    status_code=400,
                    detail=f"No GitHub token configured for repo {source_repo}"
                )

            # Determine target branch: query param > push_branch config > branch config
            if target_branch:
                branch = target_branch
            else:
                branch = repo_config.get("push_branch") or repo_config.get("branch", "main")
            message = commit_message or f"Update architecture {arch_name} v{new_version}"
            try:
                push_yaml_to_repo(
                    repo_url=source_repo,
                    token=repo_config["github_token"],
                    branch=branch,
                    file_path=source_filename,
                    yaml_content=yaml_content,
                    commit_message=message
                )
            except Exception as e:
                logger.error(f"Failed to push YAML to GitHub: {e}")
                raise HTTPException(
                    status_code=500,
                    detail=f"GitHub push failed: {str(e)}"
                )

        logger.info(f"Created new version {new_version} for: {arch_name} (from editor)")

        return {
            "message": f"New version {new_version} created",
            "architecture": new_doc,
            "created": True
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update failed: {e}")
        raise HTTPException(status_code=500, detail=f"Update failed: {str(e)}")


@router.post("/architectures/uploadjson", tags=["Architecture"])
async def upload_yaml_architecture(upload: YAMLUpload):
    """
    Upload a YAML architecture file (wrapped in JSON), validate it, and publish to MongoDB.

    **Request Body (JSON):**
    ```json
    {
        "yaml_content": "architecture:\\n  name: \\"My Architecture\\"\\n  ..."
    }
    ```

    The architecture name is automatically extracted from the YAML's `architecture.name` field.
    Each unique content gets a unique ID format: `{slug}-{hash}` (e.g., `digital-banking-platform-a1b2c3d4`).

    Parses YAML, validates against schema, and stores in MongoDB with version tracking.
    """
    try:
        # Parse YAML to JSON
        try:
            architecture_data = yaml.safe_load(upload.yaml_content)
        except yaml.YAMLError as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid YAML format: {str(e)}"
            )

        if not isinstance(architecture_data, dict):
            raise HTTPException(
                status_code=400,
                detail="YAML content must be a valid object/dictionary"
            )

        # Validate Content
        is_valid, errors = await ArchitectureService.validate_content(architecture_data)
        if not is_valid:
             raise HTTPException(
                status_code=400,
                detail={"message": "Validation failed", "errors": errors}
            )

        # Upsert Architecture
        try:
            result = await ArchitectureService.upsert_architecture(
                architecture_data,
                yaml_content=upload.yaml_content
            )
            return result
        except ValueError as ve:
             raise HTTPException(
                status_code=400,
                detail=str(ve)
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.post("/architectures/uploadyaml", tags=["Architecture"])
async def upload_raw_yaml(
    yaml_content: str = Body(..., media_type="text/plain")
):
    """
    Upload a YAML architecture file as raw text, validate it, and publish to MongoDB.

    **Request Body:** Raw YAML text (Content-Type: text/plain or text/yaml)

    The architecture name is extracted from the YAML's `architecture.name` field.

    **Example using cURL:**
    ```bash
    curl -X POST http://localhost:8003/api/architectures/uploadyaml \\
      -H "Content-Type: text/plain" \\
      --data-binary @samples/banking-platform.yaml
    ```

    Parses YAML, validates against schema, and stores in MongoDB with version tracking.
    Each unique content gets a unique ID based on {slug}-{hash}.
    """
    try:
        # Parse YAML to JSON
        try:
            architecture_data = yaml.safe_load(yaml_content)
        except yaml.YAMLError as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid YAML format: {str(e)}"
            )

        if not isinstance(architecture_data, dict):
            raise HTTPException(
                status_code=400,
                detail="YAML content must be a valid object/dictionary"
            )

        # Validate Content
        is_valid, errors = await ArchitectureService.validate_content(architecture_data)
        if not is_valid:
             raise HTTPException(
                status_code=400,
                detail={"message": "Validation failed", "errors": errors}
            )

        # Upsert Architecture
        try:
            result = await ArchitectureService.upsert_architecture(
                architecture_data,
                yaml_content=yaml_content
            )
            return result
        except ValueError as ve:
             raise HTTPException(
                status_code=400,
                detail=str(ve)
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Raw upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.delete("/architectures/{id}", tags=["Architecture"])
async def delete_architecture(id: str):
    """
    Delete an architecture document from MongoDB.

    Returns success message if deleted.
    """
    try:
        # Check if architecture exists
        existing = await architectures.find_one({"_id": id})
        if not existing:
            raise HTTPException(status_code=404, detail="Architecture not found")

        # Delete the document
        result = await architectures.delete_one({"_id": id})

        if result.deleted_count == 0:
            raise HTTPException(status_code=500, detail="Failed to delete architecture")

        logger.info(f"Deleted architecture: {existing.get('name')} v{existing.get('version')}")

        return {
            "message": f"Architecture '{existing.get('name')}' v{existing.get('version')} deleted successfully",
            "deleted_id": id
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete failed: {e}")
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")


class CloneRequest(BaseModel):
    new_name: Optional[str] = None


@router.post("/architectures/{id}/clone", tags=["Architecture"])
async def clone_architecture(id: str, clone_request: CloneRequest = None):
    """
    Clone an architecture document with a new name.

    If no new_name is provided, defaults to "Copy of {original_name}".
    Creates a new document with version 1.
    """
    try:
        # Get original architecture
        original = await architectures.find_one({"_id": id})
        if not original:
            raise HTTPException(status_code=404, detail="Architecture not found")

        # Determine new name
        original_name = original.get("name", "Untitled")
        new_name = clone_request.new_name if clone_request and clone_request.new_name else f"Copy of {original_name}"

        # Clone content and update name in content
        new_content = original.get("content", {}).copy()
        if "architecture" in new_content:
            new_content["architecture"]["name"] = new_name

        # Generate new SHA hash
        content_str = yaml.dump(new_content, sort_keys=True)
        new_sha = hashlib.sha256(content_str.encode()).hexdigest()

        # Generate new unique ID
        new_id = generate_architecture_id(new_name, new_sha)

        # Check if this exact content already exists
        duplicate = await architectures.find_one({"_id": new_id})
        if duplicate:
            return {
                "message": "A clone with this exact content already exists",
                "architecture": duplicate,
                "created": False
            }

        # Create new document
        new_doc = {
            "_id": new_id,
            "name": new_name,
            "content": new_content,
            "sha": new_sha,
            "version": 1,
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "status": "draft"
        }

        await architectures.insert_one(new_doc)

        logger.info(f"Cloned architecture '{original_name}' to '{new_name}'")

        return {
            "message": f"Architecture cloned as '{new_name}'",
            "architecture": new_doc,
            "created": True
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Clone failed: {e}")
        raise HTTPException(status_code=500, detail=f"Clone failed: {str(e)}")


class DiffRequest(BaseModel):
    """Request model for comparing two architecture versions."""
    left_id: str
    right_id: str


def compute_json_diff(left: dict, right: dict, path: str = "") -> list:
    """
    Compute differences between two JSON objects recursively.

    Returns a list of changes with type: 'added', 'removed', 'modified'.
    """
    changes = []

    # Get all keys from both objects
    all_keys = set(left.keys()) | set(right.keys())

    for key in sorted(all_keys):
        current_path = f"{path}.{key}" if path else key
        left_val = left.get(key)
        right_val = right.get(key)

        if key not in left:
            # Key was added
            changes.append({
                "type": "added",
                "path": current_path,
                "value": right_val
            })
        elif key not in right:
            # Key was removed
            changes.append({
                "type": "removed",
                "path": current_path,
                "value": left_val
            })
        elif left_val != right_val:
            # Value changed
            if isinstance(left_val, dict) and isinstance(right_val, dict):
                # Recurse into nested objects
                changes.extend(compute_json_diff(left_val, right_val, current_path))
            elif isinstance(left_val, list) and isinstance(right_val, list):
                # Handle list differences
                changes.append({
                    "type": "modified",
                    "path": current_path,
                    "old_value": left_val,
                    "new_value": right_val
                })
            else:
                changes.append({
                    "type": "modified",
                    "path": current_path,
                    "old_value": left_val,
                    "new_value": right_val
                })

    return changes


@router.post("/architectures/diff", tags=["Architecture"])
async def compare_architecture_versions(request: DiffRequest):
    """
    Compare two architecture versions and return their differences.

    Takes two architecture IDs and returns:
    - Metadata for both versions
    - List of changes (added, removed, modified fields)
    - Summary statistics
    """
    try:
        # Fetch both architectures
        left_arch = await architectures.find_one({"_id": request.left_id})
        right_arch = await architectures.find_one({"_id": request.right_id})

        if not left_arch:
            raise HTTPException(
                status_code=404,
                detail=f"Left architecture not found: {request.left_id}"
            )
        if not right_arch:
            raise HTTPException(
                status_code=404,
                detail=f"Right architecture not found: {request.right_id}"
            )

        # Extract content for comparison
        left_content = left_arch.get("content", {})
        right_content = right_arch.get("content", {})

        # Compute differences
        changes = compute_json_diff(left_content, right_content)

        # Calculate summary statistics
        added_count = sum(1 for c in changes if c["type"] == "added")
        removed_count = sum(1 for c in changes if c["type"] == "removed")
        modified_count = sum(1 for c in changes if c["type"] == "modified")

        return {
            "left": {
                "id": left_arch["_id"],
                "name": left_arch.get("name"),
                "version": left_arch.get("version"),
                "last_updated": left_arch.get("last_updated"),
                "content": left_content
            },
            "right": {
                "id": right_arch["_id"],
                "name": right_arch.get("name"),
                "version": right_arch.get("version"),
                "last_updated": right_arch.get("last_updated"),
                "content": right_content
            },
            "changes": changes,
            "summary": {
                "total_changes": len(changes),
                "added": added_count,
                "removed": removed_count,
                "modified": modified_count
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Diff comparison failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Diff comparison failed: {str(e)}"
        )


# =============================================================================
# Repository Configuration Management
# =============================================================================

def generate_repo_id(repo_url: str) -> str:
    """Generate a unique ID from repo URL (owner/repo -> owner-repo)."""
    return repo_url.replace("/", "-").lower()


@router.get("/repos", tags=["Repository Config"])
async def list_repos():
    """
    List all configured repositories.

    Returns all repo configurations (PAT tokens are masked).
    """
    repos = await repo_configs.find().to_list(100)
    # Mask tokens in response
    for repo in repos:
        if repo.get("github_token"):
            token = repo["github_token"]
            repo["github_token"] = f"{token[:4]}...{token[-4:]}" if len(token) > 8 else "****"
    return repos


@router.get("/repos/{repo_id}", tags=["Repository Config"])
async def get_repo(repo_id: str):
    """
    Get a specific repository configuration.
    """
    repo = await repo_configs.find_one({"_id": repo_id})
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    # Mask token
    if repo.get("github_token"):
        token = repo["github_token"]
        repo["github_token"] = f"{token[:4]}...{token[-4:]}" if len(token) > 8 else "****"
    return repo


@router.post("/repos", tags=["Repository Config"])
async def create_repo(repo_data: dict = Body(...)):
    """
    Create a new repository configuration.

    Required fields:
    - repo_url: Repository in 'owner/repo' format
    - github_token: Personal Access Token for this repo

    Optional fields:
    - branch: Branch to sync (default: main)
    - path_filter: Path prefix filter for YAML files
    - sync_interval_minutes: Sync frequency (default: 5)
    - max_closed_prs: Max closed PRs to scan (default: 50)
    - enabled: Enable sync (default: true)
    """
    try:
        repo_url = repo_data.get("repo_url")
        github_token = repo_data.get("github_token")

        if not repo_url:
            raise HTTPException(status_code=400, detail="repo_url is required")
        if not github_token:
            raise HTTPException(status_code=400, detail="github_token is required")
        if "/" not in repo_url:
            raise HTTPException(
                status_code=400,
                detail="repo_url must be in 'owner/repo' format"
            )

        repo_id = generate_repo_id(repo_url)

        # Check if repo already exists
        existing = await repo_configs.find_one({"_id": repo_id})
        if existing:
            raise HTTPException(
                status_code=409,
                detail=f"Repository '{repo_url}' already configured"
            )

        now = datetime.now(timezone.utc)
        doc = {
            "_id": repo_id,
            "repo_url": repo_url,
            "github_token": github_token,
            "branch": repo_data.get("branch", "main"),
            "path_filter": repo_data.get("path_filter"),
            "sync_interval_minutes": repo_data.get("sync_interval_minutes", 5),
            "max_closed_prs": repo_data.get("max_closed_prs", 50),
            "enabled": repo_data.get("enabled", True),
            "last_synced_at": None,
            "created_at": now,
            "updated_at": now
        }

        await repo_configs.insert_one(doc)
        logger.info(f"Created repo config: {repo_url}")

        # Mask token in response
        doc["github_token"] = f"{github_token[:4]}...{github_token[-4:]}"
        return {"message": "Repository configured successfully", "repo": doc}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create repo config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/repos/{repo_id}", tags=["Repository Config"])
async def update_repo(repo_id: str, repo_data: dict = Body(...)):
    """
    Update a repository configuration.

    Only provided fields will be updated.
    """
    try:
        existing = await repo_configs.find_one({"_id": repo_id})
        if not existing:
            raise HTTPException(status_code=404, detail="Repository not found")

        # Build update document
        update_fields = {}
        allowed_fields = [
            "repo_url", "github_token", "branch", "path_filter",
            "sync_interval_minutes", "max_closed_prs", "enabled"
        ]

        for field in allowed_fields:
            if field in repo_data and repo_data[field] is not None:
                update_fields[field] = repo_data[field]

        if not update_fields:
            raise HTTPException(status_code=400, detail="No fields to update")

        update_fields["updated_at"] = datetime.now(timezone.utc)

        await repo_configs.update_one(
            {"_id": repo_id},
            {"$set": update_fields}
        )

        logger.info(f"Updated repo config: {repo_id}")

        # Return updated doc
        updated = await repo_configs.find_one({"_id": repo_id})
        if updated.get("github_token"):
            token = updated["github_token"]
            updated["github_token"] = f"{token[:4]}...{token[-4:]}"

        return {"message": "Repository updated successfully", "repo": updated}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update repo config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/repos/{repo_id}", tags=["Repository Config"])
async def delete_repo(repo_id: str):
    """
    Delete a repository configuration.

    This does NOT delete architectures synced from this repo.
    """
    try:
        existing = await repo_configs.find_one({"_id": repo_id})
        if not existing:
            raise HTTPException(status_code=404, detail="Repository not found")

        await repo_configs.delete_one({"_id": repo_id})
        logger.info(f"Deleted repo config: {repo_id}")

        return {"message": f"Repository '{existing['repo_url']}' deleted"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete repo config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/repos/{repo_id}/sync", tags=["Repository Config"])
async def trigger_repo_sync(repo_id: str):
    """
    Trigger a sync for a specific repository.

    Returns the sync log entry.
    """
    from app.sync import sync_single_repo

    try:
        repo = await repo_configs.find_one({"_id": repo_id})
        if not repo:
            raise HTTPException(status_code=404, detail="Repository not found")

        if not repo.get("enabled"):
            raise HTTPException(
                status_code=400,
                detail="Repository sync is disabled"
            )

        # Trigger sync
        result = await sync_single_repo(repo)
        await sse_manager.broadcast("sync_status", {
            "repo_id": repo_id,
            "repo_url": repo["repo_url"],
            **result
        })

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to trigger sync for {repo_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# Sync Logs
# =============================================================================

@router.get("/sync-logs", tags=["Sync Logs"])
async def list_sync_logs(
    repo_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50
):
    """
    List sync logs with optional filtering.

    Query params:
    - repo_id: Filter by repository
    - status: Filter by status (success, error, partial, running)
    - limit: Max results (default 50)
    """
    query = {}
    if repo_id:
        query["repo_id"] = repo_id
    if status:
        query["status"] = status

    logs = await sync_logs.find(query).sort(
        "started_at", -1
    ).limit(limit).to_list(limit)

    return logs


@router.get("/sync-logs/{log_id}", tags=["Sync Logs"])
async def get_sync_log(log_id: str):
    """
    Get a specific sync log entry.
    """
    log = await sync_logs.find_one({"_id": log_id})
    if not log:
        raise HTTPException(status_code=404, detail="Sync log not found")
    return log


@router.get("/repos/{repo_id}/sync-logs", tags=["Repository Config"])
async def get_repo_sync_logs(repo_id: str, limit: int = 20):
    """
    Get sync logs for a specific repository.
    """
    repo = await repo_configs.find_one({"_id": repo_id})
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    logs = await sync_logs.find(
        {"repo_id": repo_id}
    ).sort("started_at", -1).limit(limit).to_list(limit)

    return logs
