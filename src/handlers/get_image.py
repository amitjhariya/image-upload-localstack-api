from typing import Dict, Any
from src.aws_clients import AWSClients
from src.config import Config
from src.models import ImageMetadata
from src.utils import create_response, create_binary_response, extract_path_params


def handler(event: Dict[str, Any], context: Any) -> Dict:
    """
    Lambda handler for viewing/downloading an image

    Path parameters:
    - image_id: ID of the image to retrieve
    """
    try:
        # Extract path parameters
        path_params = extract_path_params(event)
        image_id = path_params.get('image_id')

        if not image_id:
            return create_response(400, {
                'error': 'Missing image_id parameter'
            })

        # Get metadata from DynamoDB
        dynamodb_client = AWSClients.get_dynamodb_client()
        try:
            response = dynamodb_client.get_item(
                TableName=Config.DYNAMODB_TABLE_NAME,
                Key={'image_id': {'S': image_id}}
            )
        except Exception as e:
            return create_response(500, {
                'error': 'Failed to retrieve metadata',
                'message': str(e)
            })

        # Check if image exists
        if 'Item' not in response:
            return create_response(404, {
                'error': 'Image not found',
                'image_id': image_id
            })

        # Parse metadata
        metadata = ImageMetadata.from_dynamodb_item(response['Item'])

        # Get image from S3
        s3_client = AWSClients.get_s3_client()
        try:
            s3_response = s3_client.get_object(
                Bucket=Config.S3_BUCKET_NAME,
                Key=metadata.s3_key
            )
            image_data = s3_response['Body'].read()
        except s3_client.exceptions.NoSuchKey:
            return create_response(404, {
                'error': 'Image file not found in storage',
                'image_id': image_id
            })
        except Exception as e:
            return create_response(500, {
                'error': 'Failed to retrieve image from storage',
                'message': str(e)
            })

        # Return binary response
        return create_binary_response(
            200,
            image_data,
            metadata.content_type
        )

    except Exception as e:
        return create_response(500, {
            'error': 'Internal server error',
            'message': str(e)
        })
