"""
Unit tests for upload_image handler
"""
import json
import pytest
from moto import mock_s3, mock_dynamodb
from src.handlers.upload_image import handler


@mock_s3
@mock_dynamodb
def test_upload_image_success(s3_client, dynamodb_client, sample_upload_event):
    """Test successful image upload"""
    response = handler(sample_upload_event, None)

    assert response['statusCode'] == 201

    body = json.loads(response['body'])
    assert 'data' in body
    assert body['data']['user_id'] == 'test_user'
    assert body['data']['filename'] == 'test.png'
    assert 'image_id' in body['data']


@mock_s3
@mock_dynamodb
def test_upload_image_missing_fields(s3_client, dynamodb_client):
    """Test upload with missing required fields"""
    event = {
        'body': json.dumps({
            'user_id': 'test_user'
            # Missing other required fields
        })
    }

    response = handler(event, None)
    assert response['statusCode'] == 400

    body = json.loads(response['body'])
    assert 'error' in body
    assert 'missing_fields' in body


@mock_s3
@mock_dynamodb
def test_upload_image_invalid_content_type(s3_client, dynamodb_client, sample_image_data):
    """Test upload with invalid content type"""
    event = {
        'body': json.dumps({
            'user_id': 'test_user',
            'filename': 'test.txt',
            'content_type': 'text/plain',
            'image_data': sample_image_data
        })
    }

    response = handler(event, None)
    assert response['statusCode'] == 400

    body = json.loads(response['body'])
    assert 'error' in body
    assert 'Invalid content type' in body['error']


@mock_s3
@mock_dynamodb
def test_upload_image_invalid_base64(s3_client, dynamodb_client):
    """Test upload with invalid base64 data"""
    event = {
        'body': json.dumps({
            'user_id': 'test_user',
            'filename': 'test.png',
            'content_type': 'image/png',
            'image_data': 'not-valid-base64!!!'
        })
    }

    response = handler(event, None)
    assert response['statusCode'] == 400

    body = json.loads(response['body'])
    assert 'error' in body


@mock_s3
@mock_dynamodb
def test_upload_image_with_tags(s3_client, dynamodb_client, sample_image_data):
    """Test upload with tags"""
    event = {
        'body': json.dumps({
            'user_id': 'test_user',
            'filename': 'test.png',
            'content_type': 'image/png',
            'image_data': sample_image_data,
            'tags': ['vacation', 'beach', '2023']
        })
    }

    response = handler(event, None)
    assert response['statusCode'] == 201

    body = json.loads(response['body'])
    assert body['data']['tags'] == ['vacation', 'beach', '2023']


@mock_s3
@mock_dynamodb
def test_upload_image_with_description(s3_client, dynamodb_client, sample_image_data):
    """Test upload with description"""
    event = {
        'body': json.dumps({
            'user_id': 'test_user',
            'filename': 'test.png',
            'content_type': 'image/png',
            'image_data': sample_image_data,
            'description': 'My vacation photo'
        })
    }

    response = handler(event, None)
    assert response['statusCode'] == 201

    body = json.loads(response['body'])
    assert body['data']['description'] == 'My vacation photo'


@mock_s3
@mock_dynamodb
def test_upload_different_image_formats(s3_client, dynamodb_client, sample_image_data):
    """Test upload with different image formats"""
    formats = [
        ('image/jpeg', 'test.jpg'),
        ('image/jpg', 'test.jpg'),
        ('image/png', 'test.png'),
        ('image/gif', 'test.gif'),
        ('image/webp', 'test.webp')
    ]

    for content_type, filename in formats:
        event = {
            'body': json.dumps({
                'user_id': 'test_user',
                'filename': filename,
                'content_type': content_type,
                'image_data': sample_image_data
            })
        }

        response = handler(event, None)
        assert response['statusCode'] == 201, f"Failed for {content_type}"
