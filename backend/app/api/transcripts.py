"""
Transcripts API endpoints.

This module provides endpoints for retrieving transcription data.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field

from app.auth.deps import get_current_user_id
from app.db.models import Transcription
from app.db.scoped_query import ensure_user_ownership, filter_by_user
from app.db.session import AsyncSessionLocal
from app.api.pagination import PaginatedResponse, encode_cursor, decode_cursor

router = APIRouter()


# Request/Response Models


class TranscriptSegment(BaseModel):
    """Transcript segment model."""

    start: float = Field(description="Start time in seconds")
    end: float = Field(description="End time in seconds")
    text: str = Field(description="Segment text")


class TranscriptResponse(BaseModel):
    """Transcription response model."""

    id: UUID
    recording_id: UUID
    status: str
    language_code: str
    content: str
    segments: list[TranscriptSegment]
    word_count: int
    duration_ms: int
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class TranscriptListResponse(BaseModel):
    """Simplified transcript for list views."""

    id: UUID
    recording_id: UUID
    status: str
    language_code: str
    word_count: int
    duration_ms: int
    created_at: str

    class Config:
        from_attributes = True


# Endpoints


@router.get("/transcripts", response_model=PaginatedResponse[TranscriptListResponse])
async def list_transcripts(
    recording_id: Optional[UUID] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    language_code: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=100),
    cursor: Optional[str] = None,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    List transcripts for the authenticated user.

    Supports filtering by recording_id, status, and language_code.
    Uses cursor-based pagination.
    """
    async with AsyncSessionLocal() as session:
        # Build base query
        query = (
            filter_by_user(Transcription, user_id)
            .order_by(Transcription.created_at.desc())
        )

        # Apply filters
        if recording_id:
            # Verify user owns the recording
            from app.db.models import Recording
            recording = await ensure_user_ownership(Recording, recording_id, user_id, session)
            if not recording:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Recording not found"
                )
            query = query.filter(Transcription.recording_id == recording_id)

        if status_filter:
            query = query.filter(Transcription.status == status_filter)

        if language_code:
            query = query.filter(Transcription.language_code == language_code)

        # Apply cursor pagination
        if cursor:
            cursor_value = decode_cursor(cursor)
            if cursor_value:
                query = query.filter(Transcription.created_at < cursor_value)

        # Fetch items
        query = query.limit(limit + 1)  # Fetch one extra to determine if there's a next page
        result = await session.execute(query)
        transcripts = result.scalars().all()

        # Determine next cursor
        next_cursor = None
        if len(transcripts) > limit:
            next_cursor = encode_cursor(transcripts[limit].created_at)
            transcripts = transcripts[:limit]

        return PaginatedResponse(
            items=[TranscriptListResponse.model_validate(t) for t in transcripts],
            next_cursor=next_cursor,
        )


@router.get("/transcripts/{transcript_id}", response_model=TranscriptResponse)
async def get_transcript(
    transcript_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    Get a specific transcript by ID.

    Returns full transcript including segments.
    """
    async with AsyncSessionLocal() as session:
        transcript = await ensure_user_ownership(Transcription, transcript_id, user_id, session)
        if not transcript:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transcript not found"
            )

        return TranscriptResponse.model_validate(transcript)


@router.get("/recordings/{recording_id}/transcript", response_model=TranscriptResponse)
async def get_recording_transcript(
    recording_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    Get the transcript for a specific recording.

    This is a convenience endpoint that fetches the transcript
    associated with a recording.
    """
    async with AsyncSessionLocal() as session:
        # Verify user owns the recording
        from app.db.models import Recording
        recording = await ensure_user_ownership(Recording, recording_id, user_id, session)
        if not recording:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Recording not found"
            )

        # Get transcript
        result = await session.execute(
            filter_by_user(Transcription, user_id).filter(
                Transcription.recording_id == recording_id
            )
        )
        transcript = result.scalar_one_or_none()

        if not transcript:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transcript not found for this recording"
            )

        return TranscriptResponse.model_validate(transcript)
