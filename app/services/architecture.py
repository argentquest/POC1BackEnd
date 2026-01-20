"""
Architecture Business Service.

This module encapsulates the core business logic for handling Architecture Definitions.
It provides methods to validate content against the schema and to upsert (create or update)
architectures in the database while handling versioning and idempotency.
"""

import logging
import yaml
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
from app.database import db, architectures
from app.utils import generate_architecture_id
from app.services import ArchitectureConverter
from app.config import settings

logger = logging.getLogger("archsync.service")

class ArchitectureService:
    """
    Service class for architecture-related operations.
    Contains static methods for validation and persistence.
    """
    @staticmethod
    async def validate_content(content: Dict[str, Any]) -> Tuple[bool, list]:
        """
        Validate architecture content against the schema.
        """
        try:
            schema_path = Path(settings.SAMPLES_DIR).parent / "schema" / "architecture-schema.json"
            
            if not schema_path.exists():
                logger.error(f"Schema file not found: {schema_path}")
                return False, ["Schema file not found"]

            # Initialize converter for validation
            # We don't need real directories for validation-only usage if we are careful
            converter = ArchitectureConverter(
                schema_path=schema_path,
                samples_dir=Path(settings.SAMPLES_DIR),
                output_dir=Path(settings.SAMPLES_DIR) / "json"
            )

            if not converter.load_schema():
                return False, ["Failed to load schema file"]

            return converter.validate_architecture(content)
        except Exception as e:
            logger.error(f"Validation exception: {e}")
            return False, [str(e)]

    @staticmethod
    async def upsert_architecture(
        content: Dict[str, Any],
        source_pr: Optional[int] = None,
        source_repo: Optional[str] = None,
        source_user: Optional[str] = None,
        yaml_content: Optional[str] = None,
        source_filename: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Upsert architecture content.
        - Checks for existing content (idempotency).
        - Creates new version if name exists but content differs.
        - Creates new architecture if name is new.

        Args:
            content: The architecture content dictionary.
            source_pr: Optional PR number that this architecture came from.
        """

        # 1. Extract name
        arch_name = content.get('architecture', {}).get('name')
        if not arch_name:
            raise ValueError("Architecture name not found in 'architecture.name'")

        # 2. Generate Hash
        content_str = yaml.dump(content, sort_keys=True)
        sha = hashlib.sha256(content_str.encode()).hexdigest()

        # 3. Generate ID
        unique_id = generate_architecture_id(arch_name, sha)

        # 4. Check for exact duplicate (content-based)
        existing = await architectures.find_one({"_id": unique_id})
        if existing:
            update_fields = {}
            if source_pr and not existing.get("source_pr"):
                update_fields["source_pr"] = source_pr
            if source_repo and not existing.get("source_repo"):
                update_fields["source_repo"] = source_repo
            if source_user and not existing.get("source_user"):
                update_fields["source_user"] = source_user
            if yaml_content and not existing.get("yaml_content"):
                update_fields["yaml_content"] = yaml_content
            if source_filename and not existing.get("source_filename"):
                update_fields["source_filename"] = source_filename
            if update_fields:
                await architectures.update_one(
                    {"_id": unique_id},
                    {"$set": update_fields}
                )
                existing.update(update_fields)
            return {
                "message": "Architecture already exists with same content",
                "architecture": existing,
                "created": False,
                "status": "skipped"
            }

        # 5. Check for existing name (for versioning)
        existing_by_name = await architectures.find_one(
            {"name": arch_name},
            sort=[("version", -1)]
        )

        version = 1
        if existing_by_name:
            version = existing_by_name.get("version", 0) + 1
            logger.info(f"Creating version {version} for {arch_name}")

        # 6. Create Document
        yaml_payload = yaml_content or yaml.safe_dump(content, sort_keys=False)
        new_doc = {
            "_id": unique_id,
            "name": arch_name,
            "content": content,
            "sha": sha,
            "version": version,
            "status": "validated",
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "yaml_content": yaml_payload
        }

        # Add source_pr if provided
        if source_pr:
            new_doc["source_pr"] = source_pr
        if source_repo:
            new_doc["source_repo"] = source_repo
        if source_user:
            new_doc["source_user"] = source_user
        if source_filename:
            new_doc["source_filename"] = source_filename

        await architectures.insert_one(new_doc)

        return {
            "message": f"Architecture version {version} created",
            "architecture": new_doc,
            "created": True,
            "status": "created"
        }
