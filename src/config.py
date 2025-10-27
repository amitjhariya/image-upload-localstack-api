import os
from typing import Optional

class Config:
    """Configuration class for AWS services"""

    AWS_REGION: str = os.getenv('AWS_REGION', 'us-east-1')

    # When Lambda runs inside LocalStack, it needs to use the internal endpoint
    # LocalStack automatically sets AWS_ENDPOINT_URL for Lambdas
    LOCALSTACK_ENDPOINT: Optional[str] = os.getenv(
        'AWS_ENDPOINT_URL',  # LocalStack sets this automatically
        os.getenv('LOCALSTACK_ENDPOINT', 'http://localhost:4566')
    )

    DYNAMODB_TABLE_NAME: str = os.getenv('DYNAMODB_TABLE_NAME', 'ImageMetadata')
    S3_BUCKET_NAME: str = os.getenv('S3_BUCKET_NAME', 'image-storage-bucket')

    @staticmethod
    def is_local() -> bool:
        """Check if running in local environment"""
        # Check if we're running inside LocalStack or have LocalStack endpoint configured
        return (
            Config.LOCALSTACK_ENDPOINT is not None and
            'localstack' in Config.LOCALSTACK_ENDPOINT.lower() or
            os.getenv('AWS_ENDPOINT_URL') is not None
        )
