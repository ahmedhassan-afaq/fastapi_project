"""
FastAPI routes for S3 operations.
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any

from models import (
    PresignedUploadRequest,
    PresignedUploadResponse,
    PresignedDownloadRequest,
    PresignedDownloadResponse,
    DeleteFileRequest,
    DeleteFileResponse,
    FileInfoResponse,
    HealthCheckResponse,
    AllowedFileTypesResponse,
    ErrorResponse
)
from s3_service import s3_service
from config import settings

# Create router
router = APIRouter()


@router.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """
    Health check endpoint to verify service status.
    """
    return HealthCheckResponse(
        status="healthy",
        version="1.0.0",
        aws_region=settings.aws_region,
        s3_bucket=settings.aws_s3_bucket_name
    )


@router.get("/config", response_model=AllowedFileTypesResponse)
async def get_upload_config():
    """
    Get upload configuration including allowed file types and limits.
    """
    return AllowedFileTypesResponse(
        allowed_types=settings.allowed_file_types,
        max_file_size_mb=settings.max_file_size_mb,
        presigned_url_expiration=settings.presigned_url_expiration
    )


@router.post("/upload/presigned-url", response_model=PresignedUploadResponse)
async def generate_presigned_upload_url(request: PresignedUploadRequest):
    """
    Generate a presigned URL for uploading a file to S3.
    
    This endpoint creates a secure, time-limited URL that allows direct upload
    to your S3 bucket without exposing your AWS credentials to the client.
    
    **Request Body:**
    - `file_name`: Name of the file to upload
    - `content_type`: MIME type of the file (e.g., "image/jpeg", "application/pdf")
    - `file_size`: Size of the file in bytes (optional)
    - `custom_key`: Custom S3 key for the file (optional)
    
    **Response:**
    - `presigned_url`: URL to use for uploading the file
    - `file_key`: S3 key where the file will be stored
    - `expires_in`: URL expiration time in seconds
    """
    try:
        result = s3_service.generate_presigned_upload_url(
            file_name=request.file_name,
            content_type=request.content_type,
            file_size=request.file_size,
            custom_key=request.custom_key
        )
        
        return PresignedUploadResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate presigned upload URL: {str(e)}"
        )


@router.post("/download/presigned-url", response_model=PresignedDownloadResponse)
async def generate_presigned_download_url(request: PresignedDownloadRequest):
    """
    Generate a presigned URL for downloading a file from S3.
    
    This endpoint creates a secure, time-limited URL that allows direct download
    from your S3 bucket without exposing your AWS credentials to the client.
    
    **Request Body:**
    - `file_key`: S3 key of the file to download
    
    **Response:**
    - `download_url`: URL to use for downloading the file
    - `file_key`: S3 key of the file
    - `expires_in`: URL expiration time in seconds
    """
    try:
        result = s3_service.generate_presigned_download_url(
            file_key=request.file_key
        )
        
        return PresignedDownloadResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate presigned download URL: {str(e)}"
        )


@router.get("/file/{file_key:path}", response_model=FileInfoResponse)
async def get_file_info(file_key: str):
    """
    Get information about a file in S3.
    
    **Path Parameter:**
    - `file_key`: S3 key of the file
    
    **Response:**
    - File metadata including size, type, last modified date, etc.
    """
    try:
        result = s3_service.get_file_info(file_key=file_key)
        return FileInfoResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get file info: {str(e)}"
        )


@router.delete("/file/{file_key:path}", response_model=DeleteFileResponse)
async def delete_file(file_key: str):
    """
    Delete a file from S3.
    
    **Path Parameter:**
    - `file_key`: S3 key of the file to delete
    
    **Response:**
    - Deletion status and confirmation
    """
    try:
        result = s3_service.delete_file(file_key=file_key)
        return DeleteFileResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete file: {str(e)}"
        )


@router.post("/file/{file_key:path}/delete", response_model=DeleteFileResponse)
async def delete_file_post(file_key: str):
    """
    Delete a file from S3 (POST method alternative).
    
    This is an alternative endpoint for file deletion using POST method,
    which can be useful in some scenarios where DELETE method is not preferred.
    
    **Path Parameter:**
    - `file_key`: S3 key of the file to delete
    
    **Response:**
    - Deletion status and confirmation
    """
    try:
        result = s3_service.delete_file(file_key=file_key)
        return DeleteFileResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete file: {str(e)}"
        )
