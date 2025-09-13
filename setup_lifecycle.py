"""
Setup S3 lifecycle policy to automatically delete delete markers after 90 days.
"""
import boto3
from config import settings

def setup_lifecycle_policy():
    """Setup lifecycle policy for automatic delete marker cleanup."""
    
    s3_client = boto3.client(
        's3',
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
        region_name=settings.aws_region
    )
    
    lifecycle_config = {
        'Rules': [
            {
                'ID': 'DeleteMarkersAfter90Days',
                'Status': 'Enabled',
                'Filter': {},
                'Expiration': {
                    'ExpiredObjectDeleteMarker': True,
                    'Days': 90
                },
                'NoncurrentVersionExpiration': {
                    'NoncurrentDays': 90
                }
            }
        ]
    }
    
    try:
        s3_client.put_bucket_lifecycle_configuration(
            Bucket=settings.aws_s3_bucket_name,
            LifecycleConfiguration=lifecycle_config
        )
        print(f"✅ Lifecycle policy set successfully for bucket: {settings.aws_s3_bucket_name}")
        print("📅 Delete markers will be automatically deleted after 90 days")
        print("🗑️ Old file versions will be permanently deleted after 90 days")
        
    except Exception as e:
        print(f"❌ Failed to set lifecycle policy: {str(e)}")

if __name__ == "__main__":
    setup_lifecycle_policy()
