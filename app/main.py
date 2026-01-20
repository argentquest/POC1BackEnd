"""
Main Application Entry Point.

This module initializes the FastAPI application, configuring:
- Middleware (CORS)
- Logging
- Database connections
- Background schedulers
- API routing
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.config import settings
from app.logging_config import setup_logging
from app.scheduler import start_scheduler, stop_scheduler
from app.database import init_indexes

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    setup_logging()
    await init_indexes()
    start_scheduler()
    yield
    # Shutdown
    stop_scheduler()

app = FastAPI(title="ArchSync Manager API", lifespan=lifespan)

from app.api.routes import router as api_router
app.include_router(api_router, prefix="/api/v1")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.WEB_UI_URL],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

@app.get("/")
async def root():
    return {"message": "ArchSync Manager Backend Running"}
