"""
Unit tests for delete_image handler
"""
import json
import pytest
from moto import mock_s3, mock_dynamodb
from src.handlers.delete_image import handler
from src.handlers.upload_image import handler as upload_handler
from src.handlers.get_image import handler as get_handler


@mock_s3
@mock_dynamodb
def test_delete_image_success(s3_client, dynamodb_client, sample_image_data):
    """Test successful image deletion"""
    # Upload an image first
    upload_event = {
        'body': json.dumps({
            'user_id': 'test_user',
            'filename': 'test.png',
            'content_type': 'image/png',
            'image_data': sample_image_data
        })
    }
    upload_response = upload_handler(upload_event, None)
    upload_body = json.loads(upload_response['body'])
    image_id = upload_body['data']['image_id']

    # Delete the image
    event = {
        'pathParameters': {
            'image_id': image_id
        }
    }
    response = handler(event, None)

    assert response['statusCode'] == 200

    body = json.loads(response['body'])
    assert 'message' in body
    assert body['image_id'] == image_id


@mock_s3
@mock_dynamodb
def test_delete_image_verify_removal(s3_client, dynamodb_client, sample_image_data):
    """Test that image is actually removed after deletion"""
    # Upload an image
    upload_event = {
        'body': json.dumps({
            'user_id': 'test_user',
            'filename': 'test.png',
            'content_type': 'image/png',
            'image_data': sample_image_data
        })
    }
    upload_response = upload_handler(upload_event, None)
    upload_body = json.loads(upload_response['body'])
    image_id = upload_body['data']['image_id']

    # Delete the image
    delete_event = {
        'pathParameters': {
            'image_id': image_id
        }
    }
    handler(delete_event, None)

    # Try to get the deleted image
    get_event = {
        'pathParameters': {
            'image_id': image_id
        }
    }
    get_response = get_handler(get_event, None)

    assert get_response['statusCode'] == 404


@mock_s3
@mock_dynamodb
def test_delete_image_not_found(s3_client, dynamodb_client):
    """Test deleting non-existent image"""
    event = {
        'pathParameters': {
            'image_id': 'non-existent-id'
        }
    }
    response = handler(event, None)

    assert response['statusCode'] == 404

    body = json.loads(response['body'])
    assert 'error' in body


@mock_s3
@mock_dynamodb
def test_delete_image_missing_id(s3_client, dynamodb_client):
    """Test deleting image without providing ID"""
    event = {
        'pathParameters': {}
    }
    response = handler(event, None)

    assert response['statusCode'] == 400

    body = json.loads(response['body'])
    assert 'error' in body


@mock_s3
@mock_dynamodb
def test_delete_multiple_images(s3_client, dynamodb_client, sample_image_data):
    """Test deleting multiple images"""
    # Upload multiple images
    image_ids = []
    for i in range(3):
        upload_event = {
            'body': json.dumps({
                'user_id': 'test_user',
                'filename': f'test_{i}.png',
                'content_type': 'image/png',
                'image_data': sample_image_data
            })
        }
        upload_response = upload_handler(upload_event, None)
        upload_body = json.loads(upload_response['body'])
        image_ids.append(upload_body['data']['image_id'])

    # Delete all images
    for image_id in image_ids:
        event = {
            'pathParameters': {
                'image_id': image_id
            }
        }
        response = handler(event, None)
        assert response['statusCode'] == 200

    # Verify all are deleted
    for image_id in image_ids:
        get_event = {
            'pathParameters': {
                'image_id': image_id
            }
        }
        get_response = get_handler(get_event, None)
        assert get_response['statusCode'] == 404


@mock_s3
@mock_dynamodb
def test_delete_image_idempotency(s3_client, dynamodb_client, sample_image_data):
    """Test that deleting same image twice returns appropriate response"""
    # Upload an image
    upload_event = {
        'body': json.dumps({
            'user_id': 'test_user',
            'filename': 'test.png',
            'content_type': 'image/png',
            'image_data': sample_image_data
        })
    }
    upload_response = upload_handler(upload_event, None)
    upload_body = json.loads(upload_response['body'])
    image_id = upload_body['data']['image_id']

    # Delete the image first time
    event = {
        'pathParameters': {
            'image_id': image_id
        }
    }
    response1 = handler(event, None)
    assert response1['statusCode'] == 200

    # Try to delete again
    response2 = handler(event, None)
    assert response2['statusCode'] == 404
