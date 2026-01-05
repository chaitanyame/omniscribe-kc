"""
Recordings API endpoints

Implements CRUD operations for user recordings.
"""
from fastapi import APIRouter, Depends, Query, Path
from pydantic import BaseModel, Field, validator
from typing import Optional, List
from sqlalchemy import select, func, or_, and_
from sqlalchemy.dialects.postgresql import TSVECTOR

from app.db.session import get_db
from app.auth.deps import get_current_user_id
from app.db.scoped_query import filter_by_user, ensure_user_ownership, update_by_user, delete_by_user
from app.api.pagination import PaginatedResponse, encode_cursor, decode_cursor
from app.api.idempotency import check_idempotency, store_idempotency
from app.errors import NotFoundError, ValidationError, ConflictError
from app.db.models import Recording, RecordingStatus
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


# Pydantic models
class RecordingCreateRequest(BaseModel):
    """Request model for creating a recording"""
    title: str = Field(..., min_length=1, max_length=255)
    template_code: str = Field(default="general", description="Template code (e.g., meeting, interview, classroom, brainstorm, general)")


class RecordingUpdateRequest(BaseModel):
    """Request model for updating a recording"""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    template_code: Optional[str] = Field(None, description="Template code")


class RecordingResponse(BaseModel):
    """Response model for a recording"""
    id: str
    title: str
    template_code: Optional[str]
    status: str
    duration_ms: Optional[int]
    mime_type: Optional[str]
    file_size: Optional[int]
    is_pinned: bool
    is_deleted: bool
    deleted_at: Optional[str]
    created_at: str


@router.post("/recordings", response_model=RecordingResponse, status_code=201)
async def create_recording(
    request: RecordingCreateRequest,
    user_id: str = Depends(get_current_user_id),
    db = Depends(get_db)
):
    """
    Create a new recording (metadata only, for in-browser recording flows)
    
    POST /recordings
    """
    from app.db.models import Template
    from sqlalchemy import select as slct
    
    # Get template by code
    template_query = slct(Template).where(Template.code == request.template_code)
    template_result = await db.execute(template_query)
    template = template_result.scalar_one_or_none()
    
    if not template:
        raise ValidationError(f"Template code '{request.template_code}' not found")
    
    # Create recording
    from sqlalchemy import insert
    recording = Recording(
        user_id=user_id,
        template_id=template.id if template else None,
        title=request.title,
        status=RecordingStatus.recording
    )
    
    db.add(recording)
    await db.commit()
    await db.refresh(recording)
    
    return RecordingResponse(
        id=str(recording.id),
        title=recording.title,
        template_code=template.code if template else None,
        status=recording.status.value,
        created_at=recording.created_at.isoformat()
    )


@router.get("/recordings", response_model=PaginatedResponse[RecordingResponse])
async def list_recordings(
    user_id: str = Depends(get_current_user_id),
    db = Depends(get_db),
    status: Optional[str] = Query(None, description="Filter by recording status"),
    template_code: Optional[str] = Query(None, description="Filter by template code"),
    pinned: Optional[bool] = Query(None, description="Filter by pinned status"),
    include_deleted: bool = Query(False, description="Include deleted recordings"),
    q: Optional[str] = Query(None, description="Search query (searches title and transcript)"),
    limit: int = Query(50, ge=1, le=100, description="Number of items per page"),
    cursor: Optional[str] = Query(None, description="Pagination cursor")
):
    """
    List user's recordings with filtering and pagination
    
    GET /recordings
    """
    from app.db.models import Transcription, Template
    from sqlalchemy.sql import Select
    
    # Build base query
    query = filter_by_user(Recording, user_id)
    
    # Apply filters
    if status:
        query = query.where(Recording.status == RecordingStatus(status))
    
    if template_code:
        # Join with templates to filter by template code
        query = query.join(Template, Recording.template_id == Template.id)
        query = query.where(Template.code == template_code)
    
    if pinned is not None:
        query = query.where(Recording.is_pinned == pinned)
    
    if not include_deleted:
        query = query.where(Recording.is_deleted == False)
    
    # Search query (title + transcript)
    if q:
        # Join with transcriptions for full-text search
        query = query.outerjoin(Transcription, Recording.id == Transcription.recording_id)
        search_condition = or_(
            Recording.title.ilike(f"%{q}%"),
            Transcription.content.ilike(f"%{q}%")
        )
        query = query.where(search_condition)
    
    # Apply cursor pagination
    if cursor:
        try:
            cursor_value = decode_cursor(cursor)
            # Assuming cursor is created_at timestamp
            query = query.where(Recording.created_at < cursor_value)
        except ValueError:
            raise ValidationError("Invalid cursor format")
    
    # Order by created_at DESC
    query = query.order_by(Recording.created_at.desc())
    
    # Apply limit
    query = query.limit(limit + 1)  # Fetch one extra to check if there's a next page
    
    result = await db.execute(query)
    recordings = result.scalars().all()
    recordings_list = [RecordingResponse(
        id=str(r.id),
        title=r.title,
        template_code=r.template.code if r.template else None,
        status=r.status.value,
        duration_ms=r.duration_ms,
        mime_type=r.mime_type,
        file_size=r.file_size,
        is_pinned=r.is_pinned,
        is_deleted=r.is_deleted,
        deleted_at=r.deleted_at.isoformat() if r.deleted_at else None,
        created_at=r.created_at.isoformat()
    ) for r in recordings]
    
    # Determine next cursor
    next_cursor = None
    if len(recordings_list) > limit:
        next_cursor = encode_cursor(recordings_list[limit - 1].created_at.timestamp() * 1000)
    
    return PaginatedResponse(items=recordings_list, next_cursor=next_cursor)


@router.get("/recordings/{recording_id}", response_model=RecordingResponse)
async def get_recording(
    recording_id: str = Path(..., description="Recording ID"),
    user_id: str = Depends(get_current_user_id),
    db = Depends(get_db)
):
    """
    Get a specific recording by ID
    
    GET /recordings/:id
    """
    recording = await ensure_user_ownership(
        db, Recording, recording_id, user_id,
        NotFoundError("Recording not found")
    )
    
    return RecordingResponse(
        id=str(recording.id),
        title=recording.title,
        template_code=recording.template.code if recording.template else None,
        status=recording.status.value,
        duration_ms=recording.duration_ms,
        mime_type=recording.mime_type,
        file_size=recording.file_size,
        is_pinned=recording.is_pinned,
        is_deleted=recording.is_deleted,
        deleted_at=recording.deleted_at.isoformat() if recording.deleted_at else None,
        created_at=recording.created_at.isoformat()
    )


@router.patch("/recordings/{recording_id}", response_model=RecordingResponse)
async def update_recording(
    request: RecordingUpdateRequest,
    recording_id: str = Path(..., description="Recording ID"),
    user_id: str = Depends(get_current_user_id),
    db = Depends(get_db)
):
    """
    Update recording metadata (title, template)
    
    PATCH /recordings/:id
    """
    recording = await ensure_user_ownership(
        db, Recording, recording_id, user_id,
        NotFoundError("Recording not found")
    )
    
    # Build update values
    update_values = {}
    if request.title is not None:
        update_values['title'] = request.title
    if request.template_code is not None:
        from app.db.models import Template
        from sqlalchemy import select as slct
        template_query = slct(Template).where(Template.code == request.template_code)
        template_result = await db.execute(template_query)
        template = template_result.scalar_one_or_none()
        if template:
            update_values['template_id'] = template.id
        else:
            raise ValidationError(f"Template code '{request.template_code}' not found")
    
    if update_values:
        await update_by_user(
            db, Recording, recording_id, user_id, **update_values
        )
        await db.refresh(recording)
    
    return RecordingResponse(
        id=str(recording.id),
        title=recording.title,
        template_code=recording.template.code if recording.template else None,
        status=recording.status.value,
        duration_ms=recording.duration_ms,
        mime_type=recording.mime_type,
        file_size=recording.file_size,
        is_pinned=recording.is_pinned,
        is_deleted=recording.is_deleted,
        deleted_at=recording.deleted_at.isoformat() if recording.deleted_at else None,
        created_at=recording.created_at.isoformat()
    )


@router.post("/recordings/{recording_id}/pin", status_code=200)
async def pin_recording(
    recording_id: str = Path(..., description="Recording ID"),
    user_id: str = Depends(get_current_user_id),
    db = Depends(get_db)
):
    """
    Pin a recording for quick access
    
    POST /recordings/:id/pin
    """
    recording = await ensure_user_ownership(
        db, Recording, recording_id, user_id,
        NotFoundError("Recording not found")
    )
    
    await update_by_user(
        db, Recording, recording_id, user_id,
        is_pinned=True,
        pinned_at='NOW()'
    )
    
    return {"pinned": True}


@router.delete("/recordings/{recording_id}/pin", status_code=200)
async def unpin_recording(
    recording_id: str = Path(..., description="Recording ID"),
    user_id: str = Depends(get_current_user_id),
    db = Depends(get_db)
):
    """
    Unpin a recording
    
    DELETE /recordings/:id/pin
    """
    recording = await ensure_user_ownership(
        db, Recording, recording_id, user_id,
        NotFoundError("Recording not found")
    )
    
    await update_by_user(
        db, Recording, recording_id, user_id,
        is_pinned=False,
        pinned_at=None
    )
    
    return {"pinned": False}


@router.delete("/recordings/{recording_id}", status_code=200)
async def delete_recording(
    recording_id: str = Path(..., description="Recording ID"),
    user_id: str = Depends(get_current_user_id),
    db = Depends(get_db)
):
    """
    Soft delete a recording
    
    DELETE /recordings/:id
    """
    recording = await ensure_user_ownership(
        db, Recording, recording_id, user_id,
        NotFoundError("Recording not found")
    )
    
    await delete_by_user(db, Recording, recording_id, user_id)
    
    return {"deleted": True}


@router.post("/recordings/{recording_id}/restore", status_code=200)
async def restore_recording(
    recording_id: str = Path(..., description="Recording ID"),
    user_id: str = Depends(get_current_user_id),
    db = Depends(get_db)
):
    """
    Restore a soft-deleted recording (within 7 days)
    
    POST /recordings/:id/restore
    """
    from sqlalchemy import select as slct
    from datetime import timedelta
    
    recording = await ensure_user_ownership(
        db, Recording, recording_id, user_id,
        NotFoundError("Recording not found")
    )
    
    # Check if within 7-day window
    if recording.deleted_at:
        if recording.deleted_at < (recording.created_at - timedelta(days=7)):
            raise ConflictError("Recording can only be restored within 7 days of deletion")
    
    await update_by_user(
        db, Recording, recording_id, user_id,
        is_deleted=False,
        deleted_at=None
    )
    
    return {"restored": True}
