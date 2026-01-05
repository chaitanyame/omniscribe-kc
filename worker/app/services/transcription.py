"""
Transcription service using Faster-Whisper.

This module provides functionality to transcribe audio files using the
self-hosted Faster-Whisper service.
"""

import logging
from typing import Optional
import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class TranscriptionService:
    """Service for transcribing audio using Faster-Whisper."""

    def __init__(self):
        self.whisper_url = settings.whisper_url
        self.timeout = 600  # 10 minutes for long transcriptions

    async def transcribe(
        self,
        audio_url: str,
        language_code: str = "en",
    ) -> dict:
        """
        Transcribe audio file using Faster-Whisper.

        Args:
            audio_url: URL to the audio file (can be R2 presigned URL)
            language_code: ISO 639-1 language code (default: "en")

        Returns:
            Dictionary containing:
                - text: Full transcription text
                - segments: List of segments with start, end, and text
                - language: Detected language
                - duration: Audio duration in seconds

        Raises:
            httpx.HTTPError: If the transcription request fails
        """
        url = f"{self.whisper_url}/v1/audio/transcriptions"

        payload = {
            "url": audio_url,
            "language": language_code,
            "response_format": "verbose_json",
            "timestamp_granularities": ["segment"],
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                result = response.json()

                logger.info(f"Transcription completed: {len(result.get('segments', []))} segments")

                return {
                    "text": result.get("text", ""),
                    "segments": result.get("segments", []),
                    "language": result.get("language", language_code),
                    "duration": result.get("duration", 0),
                }

        except httpx.HTTPStatusError as e:
            logger.error(f"Transcription HTTP error: {e.response.status_code} - {e.response.text}")
            raise
        except httpx.RequestError as e:
            logger.error(f"Transcription request error: {e}")
            raise
        except Exception as e:
            logger.error(f"Transcription unexpected error: {e}")
            raise


# Singleton instance
transcription_service = TranscriptionService()
