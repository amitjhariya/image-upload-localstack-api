"""
Lambda handler for generating presigned URLs for secure image uploads.
This handler creates a presigned URL that clients can use to upload images directly to S3.
"""
import json
import uuid
from datetime import datetime
from src.aws_clients import get_s3_client, get_dynamodb_resource
from src.config import Config
from src.models import ImageMetadata
from src.utils import create_response, parse_event_body, validate_image_content_type


def handler(event, context):
    """
    Generate a presigned URL for uploading an image directly to S3.

    Expected request body:
    {
        "user_id": "string (required)",
        "filename": "string (required)",
        "content_type": "string (required, e.g., 'image/jpeg')",
        "tags": ["string", ...] (optional),
        "description": "string (optional)"
    }

    Returns:
    {
        "upload_url": "presigned S3 URL for PUT request",
        "image_id": "UUID of the image",
        "s3_key": "S3 object key",
        "expires_in": 3600  # seconds
    }
    """
    try:
        # Parse request body
        body, success = parse_event_body(event)

        if not success:
            return create_response(400, body)

        # Validate required fields
        required_fields = ['user_id', 'filename', 'content_type']
        missing_fields = [field for field in required_fields if field not in body]

        if missing_fields:
            return create_response(
                400,
                {'error': f'Missing required fields: {", ".join(missing_fields)}'}
            )

        user_id = body['user_id']
        filename = body['filename']
        content_type = body['content_type']
        tags = body.get('tags', [])
        description = body.get('description', '')

        # Validate content type
        if not validate_image_content_type(content_type):
            return create_response(
                400,
                {'error': f'Invalid content type: {content_type}. Supported: image/jpeg, image/png, image/gif, image/webp, image/bmp'}
            )

        # Generate unique image ID
        image_id = str(uuid.uuid4())

        # Create S3 key
        s3_key = f"images/{image_id}/{filename}"

        # Create metadata object (to be stored after upload confirmation)
        metadata = ImageMetadata(
            image_id=image_id,
            user_id=user_id,
            filename=filename,
            content_type=content_type,
            s3_key=s3_key,
            tags=tags,
            description=description,
            file_size=0  # Will be updated after upload
        )

        # Store pending metadata in DynamoDB with a status flag
        dynamodb = get_dynamodb_resource()
        table = dynamodb.Table(Config.DYNAMODB_TABLE_NAME)

        item = metadata.to_dynamodb_item()
        item['upload_status'] = 'pending'  # Mark as pending upload

        table.put_item(Item=item)

        # Generate presigned URL for PUT operation
        # Use a client with localhost endpoint for presigned URLs to work from host
        import boto3
        import os

        if Config.is_local():
            # Create S3 client with localhost.localstack.cloud for presigned URLs
            s3_presigned_client = boto3.client(
                's3',
                endpoint_url='http://localhost.localstack.cloud:4566',
                region_name=Config.AWS_REGION,
                aws_access_key_id='test',
                aws_secret_access_key='test',
                config=boto3.session.Config(signature_version='s3v4')
            )
        else:
            s3_presigned_client = get_s3_client()

        expires_in = 3600  # URL valid for 1 hour

        presigned_url = s3_presigned_client.generate_presigned_url(
            'put_object',
            Params={
                'Bucket': Config.S3_BUCKET_NAME,
                'Key': s3_key,
                'ContentType': content_type,
                'Metadata': {
                    'image-id': image_id,
                    'user-id': user_id,
                    'filename': filename
                }
            },
            ExpiresIn=expires_in
        )

        return create_response(
            200,
            {
                'upload_url': presigned_url,
                'image_id': image_id,
                's3_key': s3_key,
                'expires_in': expires_in,
                'instructions': {
                    'method': 'PUT',
                    'headers': {
                        'Content-Type': content_type
                    },
                    'body': 'Send the binary image data as the request body',
                    'confirmation': f'After upload, call POST /images/{{image_id}}/confirm with file_size to complete'
                }
            }
        )

    except json.JSONDecodeError as e:
        print(f"JSON decode error: {str(e)}")
        return create_response(400, {'error': 'Invalid JSON in request body'})
    except Exception as e:
        import traceback
        print(f"Error generating presigned URL: {str(e)}")
        print(f"Traceback: {traceback.format_exc()}")
        return create_response(500, {'error': f'Internal server error: {str(e)}'})
