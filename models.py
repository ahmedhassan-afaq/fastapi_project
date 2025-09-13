"""
Pydantic models for request and response schemas.
"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, validator


class PresignedUploadRequest(BaseModel):
    """Request model for generating presigned upload URL."""
    
    file_name: str = Field(..., description="Name of the file to upload")
    content_type: str = Field(..., description="MIME type of the file")
    file_size: Optional[int] = Field(None, description="Size of the file in bytes")
    custom_key: Optional[str] = Field(None, description="Custom S3 key for the file")
    
    @validator('file_name')
    def validate_file_name(cls, v):
        if not v or not v.strip():
            raise ValueError('File name cannot be empty')
        return v.strip()
    
    @validator('content_type')
    def validate_content_type(cls, v):
        if not v or not v.strip():
            raise ValueError('Content type cannot be empty')
        return v.strip()
    
    @validator('file_size')
    def validate_file_size(cls, v):
        if v is not None and v <= 0:
            raise ValueError('File size must be positive')
        return v


class PresignedUploadResponse(BaseModel):
    """Response model for presigned upload URL."""
    
    presigned_url: str = Field(..., description="Presigned URL for uploading the file")
    file_key: str = Field(..., description="S3 key for the uploaded file")
    bucket_name: str = Field(..., description="S3 bucket name")
    content_type: str = Field(..., description="MIME type of the file")
    expires_in: int = Field(..., description="URL expiration time in seconds")
    file_name: str = Field(..., description="Original file name")
    file_size: Optional[int] = Field(None, description="Size of the file in bytes")


class PresignedDownloadRequest(BaseModel):
    """Request model for generating presigned download URL."""
    
    file_key: str = Field(..., description="S3 key of the file to download")
    
    @validator('file_key')
    def validate_file_key(cls, v):
        if not v or not v.strip():
            raise ValueError('File key cannot be empty')
        return v.strip()


class PresignedDownloadResponse(BaseModel):
    """Response model for presigned download URL."""
    
    download_url: str = Field(..., description="Presigned URL for downloading the file")
    file_key: str = Field(..., description="S3 key of the file")
    expires_in: int = Field(..., description="URL expiration time in seconds")


class DeleteFileRequest(BaseModel):
    """Request model for deleting a file."""
    
    file_key: str = Field(..., description="S3 key of the file to delete")
    
    @validator('file_key')
    def validate_file_key(cls, v):
        if not v or not v.strip():
            raise ValueError('File key cannot be empty')
        return v.strip()


class DeleteFileResponse(BaseModel):
    """Response model for file deletion."""
    
    message: str = Field(..., description="Deletion status message")
    file_key: str = Field(..., description="S3 key of the deleted file")
    deleted: bool = Field(..., description="Whether the file was successfully deleted")


class FileInfoResponse(BaseModel):
    """Response model for file information."""
    
    file_key: str = Field(..., description="S3 key of the file")
    content_type: Optional[str] = Field(None, description="MIME type of the file")
    content_length: Optional[int] = Field(None, description="Size of the file in bytes")
    last_modified: Optional[datetime] = Field(None, description="Last modification time")
    etag: Optional[str] = Field(None, description="ETag of the file")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="File metadata")


class ErrorResponse(BaseModel):
    """Error response model."""
    
    detail: str = Field(..., description="Error message")
    error_code: Optional[str] = Field(None, description="Error code")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Error timestamp")


class HealthCheckResponse(BaseModel):
    """Health check response model."""
    
    status: str = Field(..., description="Service status")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Check timestamp")
    version: str = Field(..., description="API version")
    aws_region: str = Field(..., description="AWS region")
    s3_bucket: str = Field(..., description="S3 bucket name")


class AllowedFileTypesResponse(BaseModel):
    """Response model for allowed file types."""
    
    allowed_types: list = Field(..., description="List of allowed MIME types")
    max_file_size_mb: int = Field(..., description="Maximum file size in MB")
    presigned_url_expiration: int = Field(..., description="Presigned URL expiration in seconds")


class RestoreFileResponse(BaseModel):
    """Response model for file restoration."""
    
    message: str = Field(..., description="Restoration status message")
    file_key: str = Field(..., description="S3 key of the restored file")
    restored: bool = Field(..., description="Whether the file was successfully restored")


class PermanentDeleteResponse(BaseModel):
    """Response model for permanent file deletion."""
    
    message: str = Field(..., description="Deletion status message")
    file_key: str = Field(..., description="S3 key of the deleted file")
    versions_deleted: int = Field(..., description="Number of versions deleted")
    permanently_deleted: bool = Field(..., description="Whether the file was permanently deleted")


class DeletedFileInfo(BaseModel):
    """Model for deleted file information."""
    
    id: int = Field(..., description="Database ID")
    file_key: str = Field(..., description="S3 key of the file")
    file_name: str = Field(..., description="Original file name")
    content_type: str = Field(..., description="MIME type of the file")
    file_size: Optional[int] = Field(None, description="Size of the file in bytes")
    bucket_name: str = Field(..., description="S3 bucket name")
    s3_version_id: Optional[str] = Field(None, description="S3 version ID of delete marker")
    is_deleted: bool = Field(..., description="Whether the file is deleted")
    deleted_at: Optional[datetime] = Field(None, description="Deletion timestamp")
    created_at: datetime = Field(..., description="Creation timestamp")


class ListDeletedFilesResponse(BaseModel):
    """Response model for listing deleted files."""
    
    deleted_files: list = Field(..., description="List of deleted files")
    count: int = Field(..., description="Number of deleted files")


class FileVersionInfo(BaseModel):
    """Model for file version information."""
    
    version_id: str = Field(..., description="S3 version ID")
    is_latest: bool = Field(..., description="Whether this is the latest version")
    last_modified: datetime = Field(..., description="Last modification time")
    size: int = Field(..., description="Size of the file in bytes")
    storage_class: str = Field(..., description="S3 storage class")


class DeleteMarkerInfo(BaseModel):
    """Model for delete marker information."""
    
    version_id: str = Field(..., description="S3 version ID of delete marker")
    is_latest: bool = Field(..., description="Whether this is the latest delete marker")
    last_modified: datetime = Field(..., description="Deletion timestamp")


class FileVersionsResponse(BaseModel):
    """Response model for file versions."""
    
    file_key: str = Field(..., description="S3 key of the file")
    versions: list = Field(..., description="List of file versions")
    delete_markers: list = Field(..., description="List of delete markers")
    total_versions: int = Field(..., description="Total number of versions")
    total_delete_markers: int = Field(..., description="Total number of delete markers")