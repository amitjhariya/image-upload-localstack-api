import json
import base64
from typing import Dict, Any
from src.aws_clients import AWSClients
from src.config import Config
from src.models import ImageMetadata
from src.utils import create_response, parse_event_body, validate_image_content_type


def handler(event: Dict[str, Any], context: Any) -> Dict:
    """
    Lambda handler for uploading images with metadata

    Expected request body:
    {
        "user_id": "user123",
        "filename": "photo.jpg",
        "content_type": "image/jpeg",
        "image_data": "base64_encoded_image_data",
        "tags": ["vacation", "beach"],
        "description": "Beach vacation photo"
    }
    """
    try:
        # Parse request body
        body, success = parse_event_body(event)
        if not success:
            return create_response(400, {'error': 'Invalid request body', 'details': body.get('error')})

        # Validate required fields
        required_fields = ['user_id', 'filename', 'content_type', 'image_data']
        missing_fields = [field for field in required_fields if field not in body]

        if missing_fields:
            return create_response(400, {
                'error': 'Missing required fields',
                'missing_fields': missing_fields
            })

        # Validate content type
        if not validate_image_content_type(body['content_type']):
            return create_response(400, {
                'error': 'Invalid content type',
                'message': 'Only image files are allowed (jpeg, png, gif, webp, bmp)'
            })

        # Decode image data
        try:
            image_bytes = base64.b64decode(body['image_data'])
        except Exception as e:
            return create_response(400, {
                'error': 'Invalid image data',
                'message': 'Image data must be base64 encoded'
            })

        # Create metadata object
        metadata = ImageMetadata(
            user_id=body['user_id'],
            filename=body['filename'],
            file_size=len(image_bytes),
            content_type=body['content_type'],
            tags=body.get('tags', []),
            description=body.get('description', '')
        )

        # Upload to S3
        s3_client = AWSClients.get_s3_client()
        try:
            s3_client.put_object(
                Bucket=Config.S3_BUCKET_NAME,
                Key=metadata.s3_key,
                Body=image_bytes,
                ContentType=metadata.content_type,
                Metadata={
                    'user_id': metadata.user_id,
                    'image_id': metadata.image_id
                }
            )
        except Exception as e:
            return create_response(500, {
                'error': 'Failed to upload image to S3',
                'message': str(e)
            })

        # Store metadata in DynamoDB
        dynamodb_client = AWSClients.get_dynamodb_client()
        try:
            dynamodb_client.put_item(
                TableName=Config.DYNAMODB_TABLE_NAME,
                Item=metadata.to_dynamodb_item()
            )
        except Exception as e:
            # Rollback: delete from S3 if DynamoDB fails
            try:
                s3_client.delete_object(
                    Bucket=Config.S3_BUCKET_NAME,
                    Key=metadata.s3_key
                )
            except:
                pass

            return create_response(500, {
                'error': 'Failed to store metadata',
                'message': str(e)
            })

        return create_response(201, {
            'message': 'Image uploaded successfully',
            'data': metadata.to_dict()
        })

    except Exception as e:
        return create_response(500, {
            'error': 'Internal server error',
            'message': str(e)
        })
