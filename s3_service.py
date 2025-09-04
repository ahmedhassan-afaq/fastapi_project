"""
S3 service module for handling file operations and presigned URLs.
"""
import boto3
import uuid
from datetime import datetime
from typing import Dict, Optional, Any
from botocore.exceptions import ClientError, NoCredentialsError
from fastapi import HTTPException

from config import settings


class S3Service:
    """Service class for S3 operations."""
    
    def __init__(self):
        """Initialize S3 client with AWS credentials."""
        try:
            # Configure S3 client with regional endpoint
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.aws_region,
                endpoint_url=f'https://s3.{settings.aws_region}.amazonaws.com'
            )
            self.bucket_name = settings.aws_s3_bucket_name
        except NoCredentialsError:
            raise HTTPException(
                status_code=500,
                detail="AWS credentials not found. Please check your environment variables."
            )
    
    def generate_presigned_upload_url(
        self,
        file_name: str,
        content_type: str,
        file_size: Optional[int] = None,
        custom_key: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate a presigned URL for uploading a file to S3.
        
        Args:
            file_name: Original name of the file
            content_type: MIME type of the file
            file_size: Size of the file in bytes (optional)
            custom_key: Custom S3 key for the file (optional)
            
        Returns:
            Dictionary containing presigned URL and file information
            
        Raises:
            HTTPException: If presigned URL generation fails
        """
        try:
            # Validate content type
            if content_type not in settings.allowed_file_types:
                raise HTTPException(
                    status_code=400,
                    detail=f"File type {content_type} is not allowed. Allowed types: {settings.allowed_file_types}"
                )
            
            # Generate unique file key
            if custom_key:
                file_key = custom_key
            else:
                # Create a unique key with timestamp and UUID
                timestamp = datetime.now().strftime("%Y/%m/%d")
                unique_id = str(uuid.uuid4())
                file_extension = file_name.split('.')[-1] if '.' in file_name else ''
                file_key = f"uploads/{timestamp}/{unique_id}.{file_extension}"
            
            # Generate presigned URL for PUT operation
            presigned_url = self.s3_client.generate_presigned_url(
                'put_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': file_key,
                    'ContentType': content_type,
                },
                ExpiresIn=settings.presigned_url_expiration
            )
            
            return {
                "presigned_url": presigned_url,
                "file_key": file_key,
                "bucket_name": self.bucket_name,
                "content_type": content_type,
                "expires_in": settings.presigned_url_expiration,
                "file_name": file_name,
                "file_size": file_size
            }
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'NoSuchBucket':
                raise HTTPException(
                    status_code=404,
                    detail=f"S3 bucket '{self.bucket_name}' not found"
                )
            else:
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to generate presigned URL: {str(e)}"
                )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Unexpected error: {str(e)}"
            )
    
    def generate_presigned_download_url(self, file_key: str) -> Dict[str, Any]:
        """
        Generate a presigned URL for downloading a file from S3.
        
        Args:
            file_key: S3 key of the file
            
        Returns:
            Dictionary containing presigned download URL
            
        Raises:
            HTTPException: If presigned URL generation fails
        """
        try:
            presigned_url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': file_key,
                },
                ExpiresIn=settings.presigned_url_expiration
            )
            
            return {
                "download_url": presigned_url,
                "file_key": file_key,
                "expires_in": settings.presigned_url_expiration
            }
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'NoSuchKey':
                raise HTTPException(
                    status_code=404,
                    detail=f"File with key '{file_key}' not found"
                )
            else:
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to generate download URL: {str(e)}"
                )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Unexpected error: {str(e)}"
            )
    
    def delete_file(self, file_key: str) -> Dict[str, Any]:
        """
        Delete a file from S3.
        
        Args:
            file_key: S3 key of the file to delete
            
        Returns:
            Dictionary with deletion status
            
        Raises:
            HTTPException: If file deletion fails
        """
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=file_key
            )
            
            return {
                "message": "File deleted successfully",
                "file_key": file_key,
                "deleted": True
            }
            
        except ClientError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to delete file: {str(e)}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Unexpected error: {str(e)}"
            )
    
    def get_file_info(self, file_key: str) -> Dict[str, Any]:
        """
        Get information about a file in S3.
        
        Args:
            file_key: S3 key of the file
            
        Returns:
            Dictionary with file information
            
        Raises:
            HTTPException: If file information retrieval fails
        """
        try:
            response = self.s3_client.head_object(
                Bucket=self.bucket_name,
                Key=file_key
            )
            
            return {
                "file_key": file_key,
                "content_type": response.get('ContentType'),
                "content_length": response.get('ContentLength'),
                "last_modified": response.get('LastModified'),
                "etag": response.get('ETag'),
                "metadata": response.get('Metadata', {})
            }
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'NoSuchKey':
                raise HTTPException(
                    status_code=404,
                    detail=f"File with key '{file_key}' not found"
                )
            else:
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to get file info: {str(e)}"
                )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Unexpected error: {str(e)}"
            )


# Global S3 service instance
s3_service = S3Service()
