"""
Scheduler module for background tasks.

This module configures the APScheduler to run background jobs, specifically
polling GitHub for changes. It attempts to use MongoDB as a persistent job store
but falls back to memory if the database is unavailable.
"""

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from pymongo import MongoClient
from apscheduler.jobstores.mongodb import MongoDBJobStore
from apscheduler.jobstores.memory import MemoryJobStore
from app.config import settings
from app.database import COLL_JOBS
from app.sync import sync_github_architectures
import logging
import httpx

logger = logging.getLogger("archsync.scheduler")

# Try to use MongoDB job store, fallback to memory if authentication fails
try:
    sync_client = MongoClient(settings.MONGO_URL, serverSelectionTimeoutMS=3000)
    # Test connection
    sync_client.server_info()
    jobstores = {
        'default': MongoDBJobStore(client=sync_client, database=settings.DB_NAME, collection=COLL_JOBS)
    }
    logger.info("Using MongoDB job store for scheduler")
except Exception as e:
    logger.warning(f"Failed to connect to MongoDB for job store: {e}")
    logger.warning("Using in-memory job store (jobs will not persist across restarts)")
    sync_client = None
    jobstores = {
        'default': MemoryJobStore()
    }

scheduler = AsyncIOScheduler(jobstores=jobstores, timezone="UTC")

async def trigger_sync_loopback():
    """
    Background job to trigger the sync process.
    
    This function attempts to call the API's sync endpoint via a loopback HTTP request.
    This ensures that the sync process runs within the API's context (and logging),
    and allows other services to subscribe to the sync event if needed.
    
    If the loopback fails, it falls back to calling the sync function directly.
    """
    logger.info("Scheduler triggering sync...")
    # Loopback approach
    try:
        async with httpx.AsyncClient() as http_client:
            # Call the local API endpoint
            await http_client.post(f"{settings.API_URL}/api/v1/sync/trigger", timeout=10.0) 
    except Exception as e:
        logger.error(f"Failed to trigger sync loopback: {e}")
        # Fallback to direct call in case of network/loopback issues
        await sync_github_architectures()

def start_scheduler():
    """
    Start the background task scheduler.
    Registers the GitHub sync job to run every 5 minutes.
    """
    if not scheduler.running:
        scheduler.add_job(trigger_sync_loopback, 'interval', minutes=5, id='github_sync_job', replace_existing=True)
        scheduler.start()
        logger.info("Scheduler started.")

def stop_scheduler():
    """
    Stop the background task scheduler and clean up resources.
    """
    if scheduler.running:
        scheduler.shutdown()
        logger.info("Scheduler stopped.")
    if sync_client:
        sync_client.close()
        logger.info("MongoDB sync client closed.")
