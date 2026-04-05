from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional

class Settings(BaseSettings):
    """Application configuration settings"""
    
    # App Info
    APP_NAME: str = "FitID"
    VERSION: str = "0.1.0"
    DEBUG: bool = False
    
    # Database
    DATABASE_URL: str = "sqlite:///./fitid.db"
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day
    
    # AI/ML Settings
    MODEL_PATH: str = "./models"
    BODY_SCAN_CONFIDENCE_THRESHOLD: float = 0.7
    SKIN_ANALYSIS_SAMPLE_SIZE: int = 1000
    
    # Privacy
    ENCRYPTION_KEY: Optional[str] = None
    DATA_RETENTION_DAYS: int = 365
    
    # Business Intelligence
    ANONYMIZATION_SALT: str = "fitid-salt"
    
    class Config:
        env_file = ".env"

@lru_cache()
def get_settings() -> Settings:
    return Settings()
