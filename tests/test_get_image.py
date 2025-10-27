"""
Unit tests for get_image handler
"""
import json
import base64
import pytest
from moto import mock_s3, mock_dynamodb
from src.handlers.get_image import handler
from src.handlers.upload_image import handler as upload_handler


@mock_s3
@mock_dynamodb
def test_get_image_success(s3_client, dynamodb_client, sample_image_data):
    """Test successful image retrieval"""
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

    # Get the image
    event = {
        'pathParameters': {
            'image_id': image_id
        }
    }
    response = handler(event, None)

    assert response['statusCode'] == 200
    assert response['isBase64Encoded'] is True
    assert response['headers']['Content-Type'] == 'image/png'
    assert 'body' in response


@mock_s3
@mock_dynamodb
def test_get_image_not_found(s3_client, dynamodb_client):
    """Test getting non-existent image"""
    event = {
        'pathParameters': {
            'image_id': 'non-existent-id'
        }
    }
    response = handler(event, None)

    assert response['statusCode'] == 404

    body = json.loads(response['body'])
    assert 'error' in body
    assert 'not found' in body['error'].lower()


@mock_s3
@mock_dynamodb
def test_get_image_missing_id(s3_client, dynamodb_client):
    """Test getting image without providing ID"""
    event = {
        'pathParameters': {}
    }
    response = handler(event, None)

    assert response['statusCode'] == 400

    body = json.loads(response['body'])
    assert 'error' in body


@mock_s3
@mock_dynamodb
def test_get_image_correct_content_type(s3_client, dynamodb_client, sample_image_data):
    """Test that correct content type is returned"""
    content_types = [
        ('image/jpeg', 'test.jpg'),
        ('image/png', 'test.png'),
        ('image/gif', 'test.gif')
    ]

    for content_type, filename in content_types:
        # Upload image
        upload_event = {
            'body': json.dumps({
                'user_id': 'test_user',
                'filename': filename,
                'content_type': content_type,
                'image_data': sample_image_data
            })
        }
        upload_response = upload_handler(upload_event, None)
        upload_body = json.loads(upload_response['body'])
        image_id = upload_body['data']['image_id']

        # Get image
        event = {
            'pathParameters': {
                'image_id': image_id
            }
        }
        response = handler(event, None)

        assert response['statusCode'] == 200
        assert response['headers']['Content-Type'] == content_type


@mock_s3
@mock_dynamodb
def test_get_image_binary_data(s3_client, dynamodb_client, sample_image_data):
    """Test that binary data can be decoded correctly"""
    # Upload image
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

    # Get image
    event = {
        'pathParameters': {
            'image_id': image_id
        }
    }
    response = handler(event, None)

    assert response['statusCode'] == 200

    # Decode and verify binary data
    returned_data = base64.b64decode(response['body'])
    original_data = base64.b64decode(sample_image_data)

    assert returned_data == original_data
