"""
SQLAlchemy models for OmniScribe database tables

All models correspond to the schema defined in spec.md.
"""
from sqlalchemy import Column, String, Integer, BigInteger, Boolean, DateTime, ForeignKey, Index, UniqueConstraint, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, ENUM, JSONB, TSVECTOR
from sqlalchemy.orm import relationship
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db.session import Base


# Enums (created by migrations in 001_initial_schema.py)
RecordingStatus = ENUM(
    'recording', 'paused', 'stopping', 'uploading', 'uploaded', 'stopped', 'failed',
    name='recording_status',
    create_type=False,
    schema='public'
)

TranscriptionStatus = ENUM(
    'queued', 'processing', 'completed', 'failed', 'cancelled',
    name='transcription_status',
    create_type=False,
    schema='public'
)

InsightStatus = ENUM(
    'queued', 'processing', 'completed', 'failed', 'cancelled',
    name='insight_status',
    create_type=False,
    schema='public'
)

JobProcess = ENUM(
    'capture', 'transcription', 'insight_generation',
    name='job_process',
    create_type=False,
    schema='public'
)

JobStatus = ENUM(
    'pending', 'processing', 'completed', 'failed', 'cancelled',
    name='job_status',
    create_type=False,
    schema='public'
)

ThemePreference = ENUM(
    'light', 'dark', 'system',
    name='theme_preference',
    create_type=False,
    schema='public'
)


class Template(Base):
    """System templates for insight generation"""
    __tablename__ = 'templates'
    
    id = Column(UUID(as_uuid=True), primary_key=True, server_default='gen_random_uuid()')
    code = Column(String, nullable=False, unique=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    system_prompt = Column(String, nullable=False)
    insight_config = Column(JSONB, nullable=False)
    sort_order = Column(Integer, nullable=False, server_default='0')
    is_active = Column(Boolean, nullable=False, server_default='true')
    created_at = Column(DateTime(timezone=True), nullable=False, server_default='NOW()')
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default='NOW()')
    
    # Relationships
    recordings = relationship("Recording", back_populates="template")


class Recording(Base):
    """User audio recordings"""
    __tablename__ = 'recordings'
    
    id = Column(UUID(as_uuid=True), primary_key=True, server_default='gen_random_uuid()')
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    template_id = Column(UUID(as_uuid=True), ForeignKey('templates.id'), nullable=True)
    file_key = Column(String, nullable=True)
    title = Column(String, nullable=False)
    duration_ms = Column(BigInteger, nullable=True)
    file_size = Column(BigInteger, nullable=True)
    mime_type = Column(String, nullable=True)
    recording_location = Column(String, nullable=True)
    multipart_upload_id = Column(String, nullable=True)
    status = Column(RecordingStatus, nullable=False)
    error_message = Column(String, nullable=True)
    is_deleted = Column(Boolean, nullable=False, server_default='false', index=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    is_pinned = Column(Boolean, nullable=False, server_default='false', index=True)
    pinned_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default='NOW()', index=True)
    
    # Relationships
    template = relationship("Template", back_populates="recordings")
    transcriptions = relationship("Transcription", back_populates="recording")
    insights = relationship("Insight", back_populates="recording")
    jobs = relationship("Job", back_populates="recording")


class Transcription(Base):
    """Audio transcription results"""
    __tablename__ = 'transcriptions'
    
    id = Column(UUID(as_uuid=True), primary_key=True, server_default='gen_random_uuid()')
    content = Column(String, nullable=False)
    language = Column(String, nullable=True)
    confidence_score = Column(Integer, nullable=True)
    segments = Column(JSONB, nullable=True)
    word_count = Column(Integer, nullable=True)
    status = Column(TranscriptionStatus, nullable=False)
    error_message = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default='NOW()')
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default='NOW()')
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    recording_id = Column(UUID(as_uuid=True), ForeignKey('recordings.id'), nullable=False)
    content_tsv = Column(TSVECTOR, nullable=True)
    
    # Relationships
    recording = relationship("Recording", back_populates="transcriptions")


class Insight(Base):
    """AI-generated insights from transcriptions"""
    __tablename__ = 'insights'
    
    id = Column(UUID(as_uuid=True), primary_key=True, server_default='gen_random_uuid()')
    content = Column(JSONB, nullable=False)
    model_used = Column(String, nullable=True)
    prompt_tokens = Column(Integer, nullable=True)
    completion_tokens = Column(Integer, nullable=True)
    status = Column(InsightStatus, nullable=False)
    error_message = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default='NOW()')
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default='NOW()')
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    recording_id = Column(UUID(as_uuid=True), ForeignKey('recordings.id'), nullable=False)
    
    # Relationships
    recording = relationship("Recording", back_populates="insights")


class Job(Base):
    """Background job queue for transcription and insight generation"""
    __tablename__ = 'job_queue'
    
    id = Column(UUID(as_uuid=True), primary_key=True, server_default='gen_random_uuid()')
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    recording_id = Column(UUID(as_uuid=True), ForeignKey('recordings.id'), nullable=False)
    job_type = Column(JobProcess, nullable=False)
    status = Column(JobStatus, nullable=False, server_default='pending', index=True)
    attempts = Column(Integer, nullable=False, server_default='0')
    max_attempts = Column(Integer, nullable=False, server_default='3')
    next_retry_at = Column(DateTime(timezone=True), nullable=True, index=True)
    error_code = Column(String, nullable=True)
    error_details = Column(JSONB, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default='NOW()', index=True)
    
    # Relationships
    recording = relationship("Recording", back_populates="jobs")


class UserPreference(Base):
    """User settings and preferences (BFF-compatible)"""
    __tablename__ = 'user_preferences'
    
    user_id = Column(UUID(as_uuid=True), primary_key=True, nullable=False)
    full_name = Column(String, nullable=True)
    avatar_url = Column(String, nullable=True)
    default_template_id = Column(UUID(as_uuid=True), ForeignKey('templates.id'), nullable=True)
    preferred_ai_model = Column(String, nullable=True)
    transcription_language = Column(String, nullable=True)
    theme = Column(ThemePreference, nullable=False, server_default='system')
    auto_generate_insights = Column(Boolean, nullable=False, server_default='true')
    created_at = Column(DateTime(timezone=True), nullable=False, server_default='NOW()')
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default='NOW()')
    
    # Relationships
    template = relationship("Template")


class IdempotencyKey(Base):
    """Idempotency keys for retry-safe writes"""
    __tablename__ = 'idempotency_keys'
    
    id = Column(UUID(as_uuid=True), primary_key=True, server_default='gen_random_uuid()')
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    idempotency_key = Column(String, nullable=False)
    request_method = Column(String, nullable=False)
    request_path = Column(String, nullable=False)
    request_hash = Column(String, nullable=False)
    response_status = Column(Integer, nullable=False)
    response_body = Column(JSONB, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default='NOW()', index=True)
    
    __table_args__ = (
        UniqueConstraint('user_id', 'idempotency_key', name='idempotency_keys_user_key_unique'),
    )
