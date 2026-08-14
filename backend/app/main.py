"""FastAPI Application Entrypoint."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, update

from app.api.auth import router as auth_router
from app.api.websites import router as websites_router
from app.api.scans import router as scans_router
from app.api.issues import router as issues_router
from app.api.providers import router as providers_router
from app.api.notifications import router as notifications_router
from app.api.poem import router as poem_router
from app.api.analytics import router as analytics_router
from app.core.config import get_settings
from app.core.db import AsyncSessionLocal
from app.core.enums import ScanStatus

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: mark any scans that were interrupted mid-run as FAILED."""
    try:
        from app.models.scan import Scan
        async with AsyncSessionLocal() as db:
            stuck_statuses = [ScanStatus.PENDING, ScanStatus.CRAWLING, ScanStatus.AUDITING]
            await db.execute(
                update(Scan)
                .where(Scan.status.in_(stuck_statuses))
                .values(
                    status=ScanStatus.FAILED,
                    error_message="Scan interrupted by server restart."
                )
            )
            await db.commit()
            logger.info("Startup: cleaned up any stuck scans.")
    except Exception as exc:
        logger.warning(f"Startup scan cleanup skipped: {exc}")
    yield


app = FastAPI(
    title="Website Intelligence Platform",
    description="Universal SEO Crawl and Audit API Gateway",
    version="0.1.0",
    lifespan=lifespan,
)

# Set up CORS middleware — use explicit allow-list from settings so that
# allow_credentials=True is safe (wildcard origin + credentials is blocked by browsers).
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Base API Router combining all sub-routers
api_router = APIRouter(prefix="/api")
api_router.include_router(auth_router)
api_router.include_router(websites_router)
api_router.include_router(scans_router)
api_router.include_router(issues_router)
api_router.include_router(providers_router)
api_router.include_router(notifications_router)
api_router.include_router(poem_router)
api_router.include_router(analytics_router)

# Mount router to FastAPI app
app.include_router(api_router)


@app.get("/")
async def root():
    """Health check endpoint for the API service."""
    return {
        "status": "healthy",
        "service": "Website Intelligence Platform API",
        "version": "0.1.0"
    }
