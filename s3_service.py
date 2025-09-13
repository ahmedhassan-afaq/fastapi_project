"""
S3 service module for handling file operations and presigned URLs with versioning.
"""
import boto3
import uuid
from datetime import datetime
from typing import Dict, Optional, Any, List
from botocore.exceptions import ClientError, NoCredentialsError
from fastapi import HTTPException

from config import settings
from database import db_manager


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
            
            # Store file record in database (will be updated with version_id after upload)
            db_manager.create_file_record(
                file_key=file_key,
                file_name=file_name,
                content_type=content_type,
                file_size=file_size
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
        Soft delete a file using S3 versioning (creates delete marker).
        
        Args:
            file_key: S3 key of the file to delete
            
        Returns:
            Dictionary with deletion status
            
        Raises:
            HTTPException: If file deletion fails
        """
        try:
            # First check if file exists in S3
            try:
                s3_response = self.s3_client.head_object(Bucket=self.bucket_name, Key=file_key)
            except ClientError as e:
                if e.response['Error']['Code'] == 'NoSuchKey':
                    raise HTTPException(
                        status_code=404,
                        detail=f"File with key '{file_key}' not found in S3"
                    )
                raise
            
            # Check if file exists in database
            file_record = db_manager.get_file_by_key(file_key)
            
            if file_record and file_record['is_deleted']:
                raise HTTPException(
                    status_code=400,
                    detail=f"File with key '{file_key}' is already deleted"
                )
            
            # Delete object (creates delete marker with versioning)
            response = self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=file_key
            )
            
            # Get the version ID of the delete marker
            delete_marker_version_id = response.get('VersionId')
            
            # Mark as deleted in database
            db_manager.mark_file_deleted(file_key, delete_marker_version_id)
            
            return {
                "message": "File deleted successfully (soft delete)",
                "file_key": file_key,
                "delete_marker_version_id": delete_marker_version_id,
                "deleted": True
            }
            
        except HTTPException:
            raise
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
    
    def restore_file(self, file_key: str) -> Dict[str, Any]:
        """
        Restore a file by removing the delete marker.
        
        Args:
            file_key: S3 key of the file to restore
            
        Returns:
            Dictionary with restoration status
            
        Raises:
            HTTPException: If file restoration fails
        """
        try:
            # Check if file exists in database and is deleted
            file_record = db_manager.get_file_by_key(file_key)
            if not file_record:
                raise HTTPException(
                    status_code=404,
                    detail=f"File with key '{file_key}' not found"
                )
            
            if not file_record['is_deleted']:
                raise HTTPException(
                    status_code=400,
                    detail=f"File with key '{file_key}' is not deleted"
                )
            
            # Get object versions to find the delete marker
            response = self.s3_client.list_object_versions(
                Bucket=self.bucket_name,
                Prefix=file_key
            )
            
            # Find the delete marker for this specific key
            delete_marker = None
            for version in response.get('DeleteMarkers', []):
                if version['Key'] == file_key:
                    delete_marker = version
                    break
            
            if not delete_marker:
                raise HTTPException(
                    status_code=404,
                    detail=f"No delete marker found for file '{file_key}'"
                )
            
            # Remove the delete marker
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=file_key,
                VersionId=delete_marker['VersionId']
            )
            
            # Mark as restored in database
            db_manager.restore_file(file_key)
            
            return {
                "message": "File restored successfully",
                "file_key": file_key,
                "restored": True
            }
            
        except HTTPException:
            raise
        except ClientError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to restore file: {str(e)}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Unexpected error: {str(e)}"
            )
            """
        List all deleted files.
        
        Args:
            limit: Maximum number of files to return
            
        Returns:
            Dictionary with list of deleted files
            
        Raises:
            HTTPException: If listing fails
        """
        try:
            deleted_files = db_manager.get_deleted_files(limit=limit)
            
            return {
                "deleted_files": deleted_files,
                "count": len(deleted_files)
            }
            
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to list deleted files: {str(e)}"
            )
    
    def permanent_delete(self, file_key: str) -> Dict[str, Any]:
        """
        Permanently delete a file and all its versions.
        
        Args:
            file_key: S3 key of the file to permanently delete
            
        Returns:
            Dictionary with deletion status
            
        Raises:
            HTTPException: If permanent deletion fails
        """
        try:
            # Check if file exists in database
            file_record = db_manager.get_file_by_key(file_key)
            if not file_record:
                raise HTTPException(
                    status_code=404,
                    detail=f"File with key '{file_key}' not found"
                )
            
            # Get all versions of the object
            response = self.s3_client.list_object_versions(
                Bucket=self.bucket_name,
                Prefix=file_key
            )
            
            # Delete all versions and delete markers
            versions_to_delete = []
            
            # Add object versions
            for version in response.get('Versions', []):
                if version['Key'] == file_key:
                    versions_to_delete.append({
                        'Key': version['Key'],
                        'VersionId': version['VersionId']
                    })
            
            # Add delete markers
            for delete_marker in response.get('DeleteMarkers', []):
                if delete_marker['Key'] == file_key:
                    versions_to_delete.append({
                        'Key': delete_marker['Key'],
                        'VersionId': delete_marker['VersionId']
                    })
            
            if not versions_to_delete:
                raise HTTPException(
                    status_code=404,
                    detail=f"No versions found for file '{file_key}'"
                )
            
            # Delete all versions
            if len(versions_to_delete) == 1:
                # Single version
                self.s3_client.delete_object(
                    Bucket=self.bucket_name,
                    Key=versions_to_delete[0]['Key'],
                    VersionId=versions_to_delete[0]['VersionId']
                )
            else:
                # Multiple versions - use batch delete
                delete_objects = {
                    'Objects': versions_to_delete
                }
                self.s3_client.delete_objects(
                    Bucket=self.bucket_name,
                    Delete=delete_objects
                )
            
            # Remove from database
            db_manager.delete_file_record(file_key)
            
            return {
                "message": "File permanently deleted",
                "file_key": file_key,
                "versions_deleted": len(versions_to_delete),
                "permanently_deleted": True
            }
            
        except HTTPException:
            raise
        except ClientError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to permanently delete file: {str(e)}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Unexpected error: {str(e)}"
            )
    
    def get_file_versions(self, file_key: str) -> Dict[str, Any]:
        """
        Get all versions of a file.
        
        Args:
            file_key: S3 key of the file
            
        Returns:
            Dictionary with file versions
            
        Raises:
            HTTPException: If version listing fails
        """
        try:
            response = self.s3_client.list_object_versions(
                Bucket=self.bucket_name,
                Prefix=file_key
            )
            
            versions = []
            delete_markers = []
            
            # Process object versions
            for version in response.get('Versions', []):
                if version['Key'] == file_key:
                    versions.append({
                        "version_id": version['VersionId'],
                        "is_latest": version['IsLatest'],
                        "last_modified": version['LastModified'],
                        "size": version['Size'],
                        "storage_class": version['StorageClass']
                    })
            
            # Process delete markers
            for delete_marker in response.get('DeleteMarkers', []):
                if delete_marker['Key'] == file_key:
                    delete_markers.append({
                        "version_id": delete_marker['VersionId'],
                        "is_latest": delete_marker['IsLatest'],
                        "last_modified": delete_marker['LastModified']
                    })
            
            return {
                "file_key": file_key,
                "versions": versions,
                "delete_markers": delete_markers,
                "total_versions": len(versions),
                "total_delete_markers": len(delete_markers)
            }
            
        except ClientError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to get file versions: {str(e)}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Unexpected error: {str(e)}"
            )


# Global S3 service instance
s3_service = S3Service()
