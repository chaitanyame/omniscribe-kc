"""
Insights API endpoints.

This module provides endpoints for retrieving AI-generated insights.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field

from app.auth.deps import get_current_user_id
from app.db.models import Insight
from app.db.scoped_query import ensure_user_ownership, filter_by_user
from app.db.session import AsyncSessionLocal
from app.api.pagination import PaginatedResponse, encode_cursor, decode_cursor

router = APIRouter()


# Request/Response Models


class InsightResponse(BaseModel):
    """Insight response model."""

    id: UUID
    recording_id: UUID
    template_code: str
    status: str
    summary: str
    key_points: list[str]
    action_items: list[str]
    tags: list[str]
    content: dict
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class InsightListResponse(BaseModel):
    """Simplified insight for list views."""

    id: UUID
    recording_id: UUID
    template_code: str
    status: str
    summary: str
    created_at: str

    class Config:
        from_attributes = True


# Endpoints


@router.get("/insights", response_model=PaginatedResponse[InsightListResponse])
async def list_insights(
    recording_id: Optional[UUID] = None,
    template_code: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    limit: int = Query(default=50, ge=1, le=100),
    cursor: Optional[str] = None,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    List insights for authenticated user.

    Supports filtering by recording_id, template_code, and status.
    Uses cursor-based pagination.
    """
    async with AsyncSessionLocal() as session:
        # Build base query
        query = (
            filter_by_user(Insight, user_id)
            .order_by(Insight.created_at.desc())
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
            query = query.filter(Insight.recording_id == recording_id)

        if template_code:
            query = query.filter(Insight.template_code == template_code)

        if status_filter:
            query = query.filter(Insight.status == status_filter)

        # Apply cursor pagination
        if cursor:
            cursor_value = decode_cursor(cursor)
            if cursor_value:
                query = query.filter(Insight.created_at < cursor_value)

        # Fetch items
        query = query.limit(limit + 1)  # Fetch one extra to determine if there's a next page
        result = await session.execute(query)
        insights = result.scalars().all()

        # Determine next cursor
        next_cursor = None
        if len(insights) > limit:
            next_cursor = encode_cursor(insights[limit].created_at)
            insights = insights[:limit]

        return PaginatedResponse(
            items=[InsightListResponse.model_validate(i) for i in insights],
            next_cursor=next_cursor,
        )


@router.get("/insights/{insight_id}", response_model=InsightResponse)
async def get_insight(
    insight_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    Get a specific insight by ID.

    Returns full insight including all content.
    """
    async with AsyncSessionLocal() as session:
        insight = await ensure_user_ownership(Insight, insight_id, user_id, session)
        if not insight:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Insight not found"
            )

        return InsightResponse.model_validate(insight)


@router.get("/recordings/{recording_id}/insights", response_model=InsightResponse)
async def get_recording_insights(
    recording_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    Get insights for a specific recording.

    This is a convenience endpoint that fetches insights
    associated with a recording.
    """
    async with AsyncSessionLocal() as session:
        # Verify user owns recording
        from app.db.models import Recording
        recording = await ensure_user_ownership(Recording, recording_id, user_id, session)
        if not recording:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Recording not found"
            )

        # Get insights
        result = await session.execute(
            filter_by_user(Insight, user_id).filter(
                Insight.recording_id == recording_id
            )
        )
        insight = result.scalar_one_or_none()

        if not insight:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Insights not found for this recording"
            )

        return InsightResponse.model_validate(insight)
