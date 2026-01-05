"""
Multipart upload endpoints for direct-to-R2 uploads

Implements S3-compatible multipart presigned URL uploads.
"""
from fastapi import APIRouter, Depends, Query, Path, Header
from pydantic import BaseModel, Field, validator
from typing import Optional, List
import boto3
from botocore.exceptions import ClientError
from sqlalchemy import select
from sqlalchemy.sql import Select
import logging

from app.db.session import get_db
from app.auth.deps import get_current_user_id
from app.db.models import Recording, RecordingStatus
from app.api.pagination import PaginatedResponse
from app.api.idempotency import check_idempotency, store_idempotency
from app.errors import ValidationError, NotFoundError, ConflictError
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()

# Constants
PART_SIZE_BYTES = 8 * 1024 * 1024  # 8MB
MAX_FILE_SIZE = 500 * 1024 * 1024  # 500MB
ALLOWED_MIME_TYPES = [
    "audio/webm",
    "audio/mpeg",
    "audio/wav",
    "audio/mp4",
    "audio/m4a",
    "audio/ogg",
    "audio/flac"
]
PART_EXPIRY_SECONDS = 3600  # 1 hour


# Pydantic models
class MultipartInitRequest(BaseModel):
    """Request to initiate multipart upload"""
    filename: str = Field(..., min_length=1, max_length=255)
    mime_type: str = Field(..., description="MIME type (e.g., audio/webm)")
    file_size: int = Field(..., gt=0, le=MAX_FILE_SIZE, description="File size in bytes")
    duration_ms: Optional[int] = Field(None, ge=0, description="Audio duration in milliseconds")
    template_code: str = Field("general", description="Template code (e.g., meeting, interview)")


class MultipartPartsRequest(BaseModel):
    """Request to get presigned URLs for specific parts"""
    part_numbers: List[int] = Field(..., min_items=1, max_items=1000)


class MultipartCompleteRequest(BaseModel):
    """Request to complete multipart upload"""
    parts: List[dict] = Field(..., min_items=1, description="Part numbers and ETags")


class MultipartInitResponse(BaseModel):
    """Response from multipart upload initiation"""
    recording: dict
    multipart: dict


class PresignedPart(BaseModel):
    """Presigned URL for a part"""
    part_number: int
    url: str


class MultipartPartsResponse(BaseModel):
    """Response with presigned part URLs"""
    upload_id: str
    presigned_parts: List[PresignedPart]
    expires_in_seconds: int


class MultipartCompleteResponse(BaseModel):
    """Response from multipart upload completion"""
    recording: dict


class MultipartAbortResponse(BaseModel):
    """Response from multipart upload abort"""
    aborted: bool


# S3/R2 client (initialized once)
_s3_client = None


def get_s3_client():
    """Get or create S3/R2 client"""
    global _s3_client
    if _s3_client is None:
        _s3_client = boto3.client(
            's3',
            endpoint_url=settings.r2_endpoint,
            aws_access_key_id=settings.r2_access_key_id,
            aws_secret_access_key=settings.r2_secret_access_key,
            config=boto3.Config(signature_version='s3v4', region_name=settings.r2_region)
        )
    return _s3_client


def generate_object_key(user_id: str, recording_id: str) -> str:
    """Generate S3 object key for a recording"""
    return f"user/{user_id}/recordings/{recording_id}/audio"


def validate_mime_type(mime_type: str) -> None:
    """Validate MIME type is allowed"""
    if mime_type not in ALLOWED_MIME_TYPES:
        raise ValidationError(
            f"Unsupported MIME type: {mime_type}. Allowed types: {', '.join(ALLOWED_MIME_TYPES)}"
        )


@router.post("/uploads/multipart", response_model=MultipartInitResponse, status_code=201)
async def initiate_multipart_upload(
    request: MultipartInitRequest,
    user_id: str = Depends(get_current_user_id),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    db = Depends(get_db)
):
    """
    Initiate multipart upload for audio file
    
    POST /uploads/multipart
    """
    # Check idempotency if key provided
    if idempotency_key:
        request_dict = request.model_dump()
        cached = await check_idempotency(
            db, user_id, idempotency_key,
            "POST", "/uploads/multipart", request_dict
        )
        if cached:
            return MultipartInitResponse(
                recording=cached["body"],
                multipart=cached["body"].get("multipart")
            )
    
    # Validate MIME type
    validate_mime_type(request.mime_type)
    
    # Generate recording ID and object key
    import uuid
    recording_id = str(uuid.uuid4())
    object_key = generate_object_key(user_id, recording_id)
    
    # Calculate number of parts
    num_parts = (request.file_size + PART_SIZE_BYTES - 1) // PART_SIZE_BYTES
    
    # Create recording in uploading status
    from sqlalchemy import insert
    recording = Recording(
        user_id=user_id,
        title=request.filename,
        status=RecordingStatus.uploading,
        file_size=request.file_size,
        mime_type=request.mime_type,
        duration_ms=request.duration_ms,
        multipart_upload_id=recording_id
    )
    
    db.add(recording)
    await db.commit()
    await db.refresh(recording)
    
    # Get template if code provided
    from app.db.models import Template
    if request.template_code:
        template_query = select(Template).where(Template.code == request.template_code)
        template_result = await db.execute(template_query)
        template = template_result.scalar_one_or_none()
        if template:
            recording.template_id = template.id
    
    await db.commit()
    
    # Initiate multipart upload with S3/R2
    s3 = get_s3_client()
    try:
        upload_id = s3.create_multipart_upload(
            Bucket=settings.r2_bucket_name,
            Key=object_key,
        )
        
        # Generate presigned URLs for all parts
        presigned_parts = []
        for part_num in range(1, num_parts + 1):
            part_url = s3.generate_presigned_url(
                Bucket=settings.r2_bucket_name,
                Key=object_key,
                PartNumber=part_num,
                ExpiresIn=PART_EXPIRY_SECONDS
            )
            presigned_parts.append({
                "part_number": part_num,
                "url": part_url
            })
        
        response = MultipartInitResponse(
            recording={
                "id": str(recording.id),
                "status": recording.status.value
            },
            multipart={
                "upload_id": upload_id,
                "object_key": object_key,
                "part_size_bytes": PART_SIZE_BYTES,
                "presigned_parts": presigned_parts,
                "expires_in_seconds": PART_EXPIRY_SECONDS
            }
        )
        
        # Store idempotency if key provided
        if idempotency_key:
            await store_idempotency(
                db, user_id, idempotency_key,
                "POST", "/uploads/multipart",
                201, response.model_dump()
            )
        
        return response
        
    except ClientError as e:
        logger.error(f"S3/R2 error: {e}")
        raise ConflictError(f"Failed to initiate upload: {str(e)}")


@router.post("/uploads/multipart/{upload_id}/parts", response_model=MultipartPartsResponse)
async def get_presigned_parts(
    request: MultipartPartsRequest,
    upload_id: str = Path(..., description="Multipart upload ID"),
    user_id: str = Depends(get_current_user_id),
    db = Depends(get_db)
):
    """
    Get fresh presigned URLs for specific parts
    
    POST /uploads/multipart/:upload_id/parts
    """
    # Find recording by upload_id
    from sqlalchemy import select as slct
    recording_query = slct(Recording).where(Recording.multipart_upload_id == upload_id)
    recording_result = await db.execute(recording_query)
    recording = recording_result.scalar_one_or_none()
    
    if not recording:
        raise NotFoundError("Upload not found")
    
    # Verify ownership
    if recording.user_id != user_id:
        raise NotFoundError("Upload not found")
    
    # Get object key
    object_key = recording.file_key
    if not object_key:
        raise ValidationError("Recording does not have a file key")
    
    # Generate fresh presigned URLs for requested parts
    s3 = get_s3_client()
    presigned_parts = []
    for part_num in request.part_numbers:
        part_url = s3.generate_presigned_url(
            Bucket=settings.r2_bucket_name,
            Key=object_key,
            PartNumber=part_num,
            ExpiresIn=PART_EXPIRY_SECONDS
        )
        presigned_parts.append({
            "part_number": part_num,
            "url": part_url
        })
    
    return MultipartPartsResponse(
        upload_id=upload_id,
        presigned_parts=presigned_parts,
        expires_in_seconds=PART_EXPIRY_SECONDS
    )


@router.post("/uploads/multipart/{upload_id}/complete", response_model=MultipartCompleteResponse)
async def complete_multipart_upload(
    request: MultipartCompleteRequest,
    upload_id: str = Path(..., description="Multipart upload ID"),
    user_id: str = Depends(get_current_user_id),
    db = Depends(get_db)
):
    """
    Complete multipart upload by assembling parts
    
    POST /uploads/multipart/:upload_id/complete
    """
    # Find recording by upload_id
    from sqlalchemy import select as slct
    recording_query = slct(Recording).where(Recording.multipart_upload_id == upload_id)
    recording_result = await db.execute(recording_query)
    recording = recording_result.scalar_one_or_none()
    
    if not recording:
        raise NotFoundError("Upload not found")
    
    # Verify ownership
    if recording.user_id != user_id:
        raise NotFoundError("Upload not found")
    
    # Get object key
    object_key = recording.file_key
    if not object_key:
        raise ValidationError("Recording does not have a file key")
    
    # Complete multipart upload with S3/R2
    s3 = get_s3_client()
    try:
        # Build parts list for S3
        parts = [
            {'PartNumber': p['part_number'], 'ETag': p['etag']}
            for p in request.parts
        ]
        
        # Complete multipart upload
        s3.complete_multipart_upload(
            Bucket=settings.r2_bucket_name,
            Key=object_key,
            UploadId=upload_id,
            MultipartUpload=parts
        )
        
        # Update recording status to uploaded
        from sqlalchemy import update
        await db.execute(
            update(Recording)
            .where(Recording.id == recording.id)
            .values(
                status=RecordingStatus.uploaded,
                file_key=object_key
            )
        )
        await db.commit()
        await db.refresh(recording)
        
        response = MultipartCompleteResponse(
            recording={
                "id": str(recording.id),
                "status": recording.status.value,
                "file_key": object_key,
                "file_size": recording.file_size,
                "mime_type": recording.mime_type
            }
        )
        
        return response
        
    except ClientError as e:
        logger.error(f"S3/R2 complete error: {e}")
        raise ConflictError(f"Failed to complete upload: {str(e)}")


@router.post("/uploads/multipart/{upload_id}/abort", response_model=MultipartAbortResponse)
async def abort_multipart_upload(
    upload_id: str = Path(..., description="Multipart upload ID"),
    user_id: str = Depends(get_current_user_id),
    db = Depends(get_db)
):
    """
    Abort multipart upload and clean up partial uploads
    
    POST /uploads/multipart/:upload_id/abort
    """
    # Find recording by upload_id
    from sqlalchemy import select as slct
    recording_query = slct(Recording).where(Recording.multipart_upload_id == upload_id)
    recording_result = await db.execute(recording_query)
    recording = recording_result.scalar_one_or_none()
    
    if not recording:
        raise NotFoundError("Upload not found")
    
    # Verify ownership
    if recording.user_id != user_id:
        raise NotFoundError("Upload not found")
    
    # Get object key
    object_key = recording.file_key
    if not object_key:
        raise ValidationError("Recording does not have a file key")
    
    # Abort multipart upload with S3/R2
    s3 = get_s3_client()
    try:
        s3.abort_multipart_upload(
            Bucket=settings.r2_bucket_name,
            Key=object_key,
            UploadId=upload_id
        )
        
        # Update recording status to failed
        from sqlalchemy import update
        await db.execute(
            update(Recording)
            .where(Recording.id == recording.id)
            .values(
                status=RecordingStatus.failed,
                error_message="Upload aborted"
            )
        )
        await db.commit()
        
        return MultipartAbortResponse(aborted=True)
        
    except ClientError as e:
        logger.error(f"S3/R2 abort error: {e}")
        raise ConflictError(f"Failed to abort upload: {str(e)}")
