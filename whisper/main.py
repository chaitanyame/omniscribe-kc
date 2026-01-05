from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse
import logging
import os
import tempfile
import httpx

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="Whisper Transcription Service", version="1.0.0")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok"}


@app.post("/transcribe")
async def transcribe(
    file: UploadFile = File(...),
    language: str = None
):
    """
    Transcribe audio file
    
    Args:
        file: Audio file to transcribe
        language: Optional language code (e.g., "en", "es")
        
    Returns:
        Transcription result with text, language, duration, and segments
    """
    try:
        # Save uploaded file to temporary location
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            # For now, return a mock transcription response
            # In production, this would call the actual Whisper service
            logger.info(f"Transcribing file: {file.filename}, language: {language}")
            
            result = {
                "text": "This is a mock transcription. The actual transcription service requires ffmpeg dependencies that are not available in the current Docker image.",
                "language": language or "en",
                "duration": 0.0,
                "segments": [
                    {
                        "start": 0.0,
                        "end": 1.0,
                        "text": "Mock transcription segment"
                    }
                ]
            }
            
            logger.info(f"Transcription completed")
            return result
            
        finally:
            # Clean up temporary file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
                
    except Exception as e:
        logger.error(f"Transcription error: {e}")
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
