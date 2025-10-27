"""
Lambda handler for confirming image upload and updating metadata.
This handler is called after a client successfully uploads an image using a presigned URL.
"""
import json
from datetime import datetime
from src.aws_clients import get_s3_client, get_dynamodb_resource
from src.config import Config
from src.utils import create_response, parse_event_body, extract_path_params


def handler(event, context):
    """
    Confirm image upload and update metadata with actual file size.

    Path parameter:
    - image_id: UUID of the image

    Expected request body:
    {
        "file_size": number (required, actual size of uploaded file in bytes)
    }

    Returns:
    {
        "message": "Upload confirmed",
        "image_id": "UUID",
        "metadata": {...}
    }
    """
    try:
        # Extract image_id from path parameters
        path_params = extract_path_params(event)
        image_id = path_params.get('image_id')

        if not image_id:
            return create_response(400, {'error': 'Missing image_id in path'})

        # Parse request body
        body, success = parse_event_body(event)

        if not success:
            return create_response(400, body)

        file_size = body.get('file_size')

        if file_size is None:
            return create_response(400, {'error': 'Missing required field: file_size'})

        # Get DynamoDB resource
        dynamodb = get_dynamodb_resource()
        table = dynamodb.Table(Config.DYNAMODB_TABLE_NAME)

        # Retrieve pending metadata
        response = table.get_item(Key={'image_id': image_id})

        if 'Item' not in response:
            return create_response(404, {'error': 'Image metadata not found'})

        item = response['Item']

        # Check if upload was pending
        if item.get('upload_status') != 'pending':
            return create_response(
                400,
                {'error': f'Image upload status is {item.get("upload_status")}, expected pending'}
            )

        # Verify file exists in S3
        s3_client = get_s3_client()
        s3_key = item['s3_key']

        try:
            print(f"Checking S3 for bucket={Config.S3_BUCKET_NAME}, key={s3_key}")
            print(f"S3 endpoint: {Config.LOCALSTACK_ENDPOINT}")
            head_response = s3_client.head_object(
                Bucket=Config.S3_BUCKET_NAME,
                Key=s3_key
            )
            actual_file_size = head_response['ContentLength']
            print(f"File found in S3, size: {actual_file_size}")

            # Verify file size matches
            if actual_file_size != file_size:
                print(f"Warning: Provided file_size {file_size} doesn't match actual {actual_file_size}")
                file_size = actual_file_size  # Use actual size from S3

        except s3_client.exceptions.NoSuchKey as e:
            print(f"NoSuchKey error: {str(e)}")
            return create_response(
                404,
                {'error': 'Image file not found in S3. Upload may have failed.'}
            )
        except Exception as e:
            print(f"S3 head_object error: {str(e)}")
            import traceback
            print(f"Traceback: {traceback.format_exc()}")
            raise

        # Update metadata
        now = datetime.utcnow().isoformat()
        table.update_item(
            Key={'image_id': image_id},
            UpdateExpression='SET file_size = :size, upload_status = :status, updated_at = :updated',
            ExpressionAttributeValues={
                ':size': file_size,
                ':status': 'completed',
                ':updated': now
            }
        )

        # Retrieve updated item
        response = table.get_item(Key={'image_id': image_id})
        updated_item = response['Item']

        # Remove internal fields from response
        if 'upload_status' in updated_item:
            del updated_item['upload_status']

        return create_response(
            200,
            {
                'message': 'Upload confirmed successfully',
                'image_id': image_id,
                'metadata': updated_item
            }
        )

    except json.JSONDecodeError:
        return create_response(400, {'error': 'Invalid JSON in request body'})
    except Exception as e:
        print(f"Error confirming upload: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})
