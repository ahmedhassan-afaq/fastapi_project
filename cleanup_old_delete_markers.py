"""
Custom script to clean up delete markers older than 90 days.
"""
import boto3
from datetime import datetime, timedelta
from config import settings
from database import db_manager

def cleanup_old_delete_markers(days_old: int = 90):
    """
    Clean up delete markers older than specified days.
    
    Args:
        days_old: Number of days after which to clean up delete markers
    """
    
    s3_client = boto3.client(
        's3',
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
        region_name=settings.aws_region
    )
    
    cutoff_date = datetime.utcnow() - timedelta(days=days_old)
    cleaned_count = 0
    
    try:
        # Get all objects with versions
        paginator = s3_client.get_paginator('list_object_versions')
        
        for page in paginator.paginate(Bucket=settings.aws_s3_bucket_name):
            # Process delete markers
            for delete_marker in page.get('DeleteMarkers', []):
                if delete_marker['LastModified'].replace(tzinfo=None) < cutoff_date:
                    # Delete the old delete marker
                    s3_client.delete_object(
                        Bucket=settings.aws_s3_bucket_name,
                        Key=delete_marker['Key'],
                        VersionId=delete_marker['VersionId']
                    )
                    
                    # Update database if record exists
                    file_record = db_manager.get_file_by_key(delete_marker['Key'])
                    if file_record and file_record['is_deleted']:
                        # Mark as permanently deleted or remove from database
                        db_manager.delete_file_record(delete_marker['Key'])
                    
                    cleaned_count += 1
                    print(f"🗑️ Cleaned up delete marker for: {delete_marker['Key']}")
            
            # Process old versions
            for version in page.get('Versions', []):
                if (version['LastModified'].replace(tzinfo=None) < cutoff_date and 
                    not version['IsLatest']):
                    
                    # Delete old version
                    s3_client.delete_object(
                        Bucket=settings.aws_s3_bucket_name,
                        Key=version['Key'],
                        VersionId=version['VersionId']
                    )
                    
                    print(f"🗑️ Cleaned up old version for: {version['Key']}")
        
        print(f"✅ Cleanup completed. Removed {cleaned_count} old delete markers.")
        
    except Exception as e:
        print(f"❌ Cleanup failed: {str(e)}")

if __name__ == "__main__":
    cleanup_old_delete_markers(90)
