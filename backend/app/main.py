from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging

from app.errors import (
    APIError,
    ValidationError,
    NotFoundError,
    ConflictError,
    UnauthorizedError,
    ForbiddenError,
    api_error_handler,
    validation_error_handler,
    not_found_error_handler,
    conflict_error_handler,
    unauthorized_error_handler,
    forbidden_error_handler,
    generic_exception_handler,
)
from app.config import settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="OmniScribe API",
    description="OmniScribe v2 Backend-for-Frontend API",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)

# Register error handlers
app.add_exception_handler(APIError, api_error_handler)
app.add_exception_handler(ValidationError, validation_error_handler)
app.add_exception_handler(NotFoundError, not_found_error_handler)
app.add_exception_handler(ConflictError, conflict_error_handler)
app.add_exception_handler(UnauthorizedError, unauthorized_error_handler)
app.add_exception_handler(ForbiddenError, forbidden_error_handler)
app.add_exception_handler(Exception, generic_exception_handler)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "omniscribe-api"}


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "OmniScribe API",
        "version": "2.0.0",
        "docs": "/docs",
    }


# Include routers
from app.api import recordings, uploads, templates, jobs, transcripts, insights, export, settings
app.include_router(recordings.router, prefix="/api/v1", tags=["recordings"])
app.include_router(uploads.router, prefix="/api/v1", tags=["uploads"])
app.include_router(templates.router, prefix="/api/v1", tags=["templates"])
app.include_router(jobs.router, prefix="/api/v1", tags=["jobs"])
app.include_router(transcripts.router, prefix="/api/v1", tags=["transcripts"])
app.include_router(insights.router, prefix="/api/v1", tags=["insights"])
app.include_router(export.router, prefix="/api/v1", tags=["export"])
app.include_router(settings.router, prefix="/api/v1", tags=["settings"])
