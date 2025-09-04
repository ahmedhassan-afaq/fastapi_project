"""
Configuration management for the FastAPI S3 application.
"""
import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import validator, Field
from typing import Union


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # AWS Configuration
    aws_access_key_id: str
    aws_secret_access_key: str
    aws_region: str = "us-east-1"
    aws_s3_bucket_name: str
    
    # Application Configuration
    app_name: str = "S3 File Upload API"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    
    # CORS Configuration
    allowed_origins: Union[str, List[str]] = Field(default="http://localhost:3000,http://localhost:8080")
    
    # File Upload Configuration
    max_file_size_mb: int = 100
    allowed_file_types: Union[str, List[str]] = Field(default="image/jpeg,image/png,image/gif,image/webp,application/pdf,text/plain,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    
    # Presigned URL Configuration
    presigned_url_expiration: int = 3600  # 1 hour in seconds
    
    @validator('allowed_origins', pre=True)
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(',') if origin.strip()]
        elif isinstance(v, list):
            return v
        return ["http://localhost:3000", "http://localhost:8080"]
    
    @validator('allowed_file_types', pre=True)
    def parse_file_types(cls, v):
        if isinstance(v, str):
            return [file_type.strip() for file_type in v.split(',') if file_type.strip()]
        elif isinstance(v, list):
            return v
        return [
            "image/jpeg", "image/png", "image/gif", "image/webp",
            "application/pdf", "text/plain", "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()
