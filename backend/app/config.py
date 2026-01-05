import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Database
    database_url: str
    
    # GoTrue / Auth
    gotrue_url: str
    gotrue_jwt_secret: str
    
    # R2 / S3 Storage
    r2_access_key_id: str
    r2_secret_access_key: str
    r2_bucket_name: str
    r2_endpoint: str
    r2_region: str = "auto"
    
    # OpenRouter
    openrouter_api_key: str
    
    # Whisper
    whisper_url: str
    
    # Worker
    worker_poll_interval_seconds: int = 5
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    @property
    def cors_origins_list(self):
        """Get CORS origins as a list"""
        cors_value = os.getenv("CORS_ORIGINS", "http://omniscribe-kilocode.localhost,http://localhost:3000")
        return [origin.strip() for origin in cors_value.split(",") if origin.strip()]


settings = Settings()
