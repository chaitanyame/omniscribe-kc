"""
Jobs API endpoints.

This module provides endpoints for:
- Listing jobs for the authenticated user
- Canceling a job
- Starting transcription for a recording
- Starting insights generation for a recording
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field

from app.auth.deps import get_current_user_id
from app.db.models import Job, Recording, Transcription, Insight
from app.db.scoped_query import ensure_user_ownership, filter_by_user, update_by_user
from app.db.session import AsyncSessionLocal
from app.api.pagination import PaginatedResponse, encode_cursor, decode_cursor
from app.api.enums import JobProcess, JobStatus
from app.errors import NotFoundError, ConflictError, ValidationError

router = APIRouter()


# Request/Response Models


class JobResponse(BaseModel):
    """Job response model."""

    id: UUID
    recording_id: UUID
    job_type: str
    status: str
    error_code: Optional[str] = None
    error_details: Optional[dict] = None
    attempts: int
    created_at: str
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True


class StartTranscriptionRequest(BaseModel):
    """Request to start transcription."""

    language_code: Optional[str] = Field(
        default="en",
        description="ISO 639-1 language code (e.g., 'en', 'es', 'fr')",
        min_length=2,
        max_length=3,
    )


class StartInsightsRequest(BaseModel):
    """Request to start insights generation."""

    template_code: Optional[str] = Field(
        default=None,
        description="Template code to use for insights (uses recording template if not provided)",
        min_length=1,
        max_length=50,
    )


# Endpoints


@router.get("/jobs", response_model=PaginatedResponse[JobResponse])
async def list_jobs(
    recording_id: Optional[UUID] = None,
    process: Optional[JobProcess] = None,
    status_filter: Optional[JobStatus] = Query(None, alias="status"),
    limit: int = Query(default=50, ge=1, le=100),
    cursor: Optional[str] = None,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    List jobs for the authenticated user.

    Supports filtering by recording_id, process, and status.
    Uses cursor-based pagination.
    """
    async with AsyncSessionLocal() as session:
        # Build base query
        query = (
            filter_by_user(Job, user_id)
            .order_by(Job.created_at.desc())
        )

        # Apply filters
        if recording_id:
            # Verify user owns the recording
            recording = await ensure_user_ownership(Recording, recording_id, user_id, session)
            if not recording:
                raise NotFoundError("Recording not found")
            query = query.filter(Job.recording_id == recording_id)

        if process:
            query = query.filter(Job.job_type == process.value)

        if status_filter:
            query = query.filter(Job.status == status_filter.value)

        # Apply cursor pagination
        if cursor:
            cursor_value = decode_cursor(cursor)
            if cursor_value:
                query = query.filter(Job.created_at < cursor_value)

        # Fetch items
        query = query.limit(limit + 1)  # Fetch one extra to determine if there's a next page
        result = await session.execute(query)
        jobs = result.scalars().all()

        # Determine next cursor
        next_cursor = None
        if len(jobs) > limit:
            next_cursor = encode_cursor(jobs[limit].created_at)
            jobs = jobs[:limit]

        return PaginatedResponse(
            items=[JobResponse.model_validate(job) for job in jobs],
            next_cursor=next_cursor,
        )


@router.post("/jobs/{job_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_job(
    job_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    Cancel a job.

    Only pending or processing jobs can be canceled.
    Terminal jobs (completed, failed, canceled) cannot be canceled.
    """
    async with AsyncSessionLocal() as session:
        # Get job and verify ownership
        job = await ensure_user_ownership(Job, job_id, user_id, session)
        if not job:
            raise NotFoundError("Job not found")

        # Check if job can be canceled
        if job.status in ("completed", "failed", "cancelled"):
            raise ConflictError(
                f"Cannot cancel job with status '{job.status}'",
                details={"job_id": str(job_id), "status": job.status},
            )

        # Update job status to canceled
        job.status = "cancelled"
        await session.commit()

        return None


@router.post("/recordings/{recording_id}/transcribe", status_code=status.HTTP_202_ACCEPTED)
async def start_transcription(
    recording_id: UUID,
    request: StartTranscriptionRequest,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    Start transcription for a recording.

    Creates a transcription job and updates the recording status.
    Only recordings with status 'uploaded' can be transcribed.
    """
    async with AsyncSessionLocal() as session:
        # Get recording and verify ownership
        recording = await ensure_user_ownership(Recording, recording_id, user_id, session)
        if not recording:
            raise NotFoundError("Recording not found")

        # Check if recording can be transcribed
        if recording.status != "uploaded":
            raise ValidationError(
                f"Recording must be in 'uploaded' status to start transcription",
                details={"recording_id": str(recording_id), "current_status": recording.status},
            )

        # Check if transcription already exists
        existing_transcription = await session.execute(
            filter_by_user(Transcription, user_id).filter(
                Transcription.recording_id == recording_id
            )
        )
        if existing_transcription.scalar_one_or_none():
            raise ConflictError(
                "Transcription already exists for this recording",
                details={"recording_id": str(recording_id)},
            )

        # Check if transcription job already exists
        existing_job = await session.execute(
            filter_by_user(Job, user_id).filter(
                Job.recording_id == recording_id,
                Job.job_type == "transcription",
                Job.status.in_(["pending", "processing"]),
            )
        )
        if existing_job.scalar_one_or_none():
            raise ConflictError(
                "Transcription job already in progress for this recording",
                details={"recording_id": str(recording_id)},
            )

        # Create transcription record
        transcription = Transcription(
            recording_id=recording_id,
            status="pending",
            language_code=request.language_code,
            content="",
            segments=[],
            word_count=0,
            duration_ms=recording.duration_ms,
        )
        session.add(transcription)
        await session.flush()  # Get transcription ID

        # Create transcription job
        job = Job(
            recording_id=recording_id,
            job_type="transcription",
            status="pending",
            error_code=None,
            error_details=None,
            attempts=0,
        )
        session.add(job)

        # Update recording status
        recording.status = "transcribing"

        await session.commit()

        return {"job_id": job.id, "transcription_id": transcription.id}


@router.post("/recordings/{recording_id}/insights", status_code=status.HTTP_202_ACCEPTED)
async def start_insights(
    recording_id: UUID,
    request: StartInsightsRequest,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    Start insights generation for a recording.

    Creates an insights job and updates the recording status.
    Only recordings with completed transcription can generate insights.
    """
    async with AsyncSessionLocal() as session:
        # Get recording and verify ownership
        recording = await ensure_user_ownership(Recording, recording_id, user_id, session)
        if not recording:
            raise NotFoundError("Recording not found")

        # Check if recording has completed transcription
        transcription = await session.execute(
            filter_by_user(Transcription, user_id).filter(
                Transcription.recording_id == recording_id,
                Transcription.status == "completed",
            )
        )
        transcription = transcription.scalar_one_or_none()
        if not transcription:
            raise ValidationError(
                "Recording must have a completed transcription to generate insights",
                details={"recording_id": str(recording_id)},
            )

        # Determine template to use
        template_code = request.template_code or recording.template_code

        # Check if insights already exist
        existing_insight = await session.execute(
            filter_by_user(Insight, user_id).filter(
                Insight.recording_id == recording_id
            )
        )
        if existing_insight.scalar_one_or_none():
            raise ConflictError(
                "Insights already exist for this recording",
                details={"recording_id": str(recording_id)},
            )

        # Check if insights job already exists
        existing_job = await session.execute(
            filter_by_user(Job, user_id).filter(
                Job.recording_id == recording_id,
                Job.job_type == "insight_generation",
                Job.status.in_(["pending", "processing"]),
            )
        )
        if existing_job.scalar_one_or_none():
            raise ConflictError(
                "Insights job already in progress for this recording",
                details={"recording_id": str(recording_id)},
            )

        # Create insights record
        insight = Insight(
            recording_id=recording_id,
            template_code=template_code,
            status="pending",
            content={},
            summary="",
            key_points=[],
            action_items=[],
            tags=[],
        )
        session.add(insight)
        await session.flush()  # Get insight ID

        # Create insights job
        job = Job(
            recording_id=recording_id,
            job_type="insight_generation",
            status="pending",
            error_code=None,
            error_details=None,
            attempts=0,
        )
        session.add(job)

        # Update recording status
        recording.status = "generating_insights"

        await session.commit()

        return {"job_id": job.id, "insight_id": insight.id}
