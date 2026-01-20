"""
Database connection and initialization module.

This module handles the asynchronous connection to MongoDB using Motor.
It exports the database instance and provides a function to initialize indexes.
"""

from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings
import logging

logger = logging.getLogger("archsync.database")

# Collection name constants - prefixed with aar_ to avoid conflicts with existing collections
COLL_ARCHITECTURES = "aar_architectures"
COLL_PROCESSED_PRS = "aar_processed_prs"
COLL_REPO_CONFIGS = "aar_repo_configs"
COLL_SYNC_LOGS = "aar_sync_logs"
COLL_JOBS = "aar_jobs"

# global database client instance
client = AsyncIOMotorClient(settings.MONGO_URL)
db = client[settings.DB_NAME]

# Collection accessors for convenience
architectures = db[COLL_ARCHITECTURES]
processed_prs = db[COLL_PROCESSED_PRS]
repo_configs = db[COLL_REPO_CONFIGS]
sync_logs = db[COLL_SYNC_LOGS]

async def get_db():
    """
    Dependency to get the database instance.
    Useful for dependency injection in routes if needed later.
    """
    return db

async def init_indexes():
    """
    Initialize database indexes for performance optimization.
    """
    try:
        # Create indexes on architectures collection
        await architectures.create_index("name")
        await architectures.create_index("sha")
        await architectures.create_index("status")
        await architectures.create_index("last_updated")
        await architectures.create_index([("name", 1), ("version", -1)])

        # Create indexes on processed_prs collection for PR state tracking
        await processed_prs.create_index("repo_name")
        await processed_prs.create_index("pr_state")
        await processed_prs.create_index("review_status")
        await processed_prs.create_index("processed_at")
        await processed_prs.create_index([("repo_name", 1), ("pr_state", 1)])

        # Create indexes on repo_configs collection
        await repo_configs.create_index("repo_url", unique=True)
        await repo_configs.create_index("enabled")
        await repo_configs.create_index("last_synced_at")

        # Create indexes on sync_logs collection
        await sync_logs.create_index("repo_id")
        await sync_logs.create_index("repo_url")
        await sync_logs.create_index("status")
        await sync_logs.create_index("started_at")
        await sync_logs.create_index([("repo_id", 1), ("started_at", -1)])

        logger.info("Database indexes created successfully")
    except Exception as e:
        logger.warning(f"Failed to create database indexes: {e}")
        logger.warning("Application will continue without indexes (may affect performance)")
