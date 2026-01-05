"""
API Enum definitions for Pydantic models.

These are Python enums that correspond to the database ENUM types.
They are used in API request/response models.
"""
from enum import Enum


class JobProcess(str, Enum):
    """Job process types"""
    CAPTURE = "capture"
    TRANSCRIPTION = "transcription"
    INSIGHT_GENERATION = "insight_generation"


class JobStatus(str, Enum):
    """Job status types"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELED = "cancelled"


class RecordingStatus(str, Enum):
    """Recording status types"""
    RECORDING = "recording"
    PAUSED = "paused"
    STOPPING = "stopping"
    UPLOADING = "uploading"
    UPLOADED = "uploaded"
    STOPPED = "stopped"
    FAILED = "failed"


class TranscriptionStatus(str, Enum):
    """Transcription status types"""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class InsightStatus(str, Enum):
    """Insight status types"""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ThemePreference(str, Enum):
    """Theme preference types"""
    LIGHT = "light"
    DARK = "dark"
    SYSTEM = "system"
