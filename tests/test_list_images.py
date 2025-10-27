"""
Unit tests for list_images handler
"""
import json
import pytest
from moto import mock_s3, mock_dynamodb
from src.handlers.list_images import handler
from src.handlers.upload_image import handler as upload_handler


@mock_s3
@mock_dynamodb
def test_list_images_empty(s3_client, dynamodb_resource):
    """Test listing when no images exist"""
    event = {'queryStringParameters': None}
    response = handler(event, None)

    assert response['statusCode'] == 200

    body = json.loads(response['body'])
    assert body['count'] == 0
    assert body['items'] == []


@mock_s3
@mock_dynamodb
def test_list_images_with_data(s3_client, dynamodb_client, sample_image_data):
    """Test listing images when data exists"""
    # Upload test images
    for i in range(3):
        upload_event = {
            'body': json.dumps({
                'user_id': f'user_{i}',
                'filename': f'test_{i}.png',
                'content_type': 'image/png',
                'image_data': sample_image_data,
                'tags': ['test']
            })
        }
        upload_handler(upload_event, None)

    # List all images
    event = {'queryStringParameters': None}
    response = handler(event, None)

    assert response['statusCode'] == 200

    body = json.loads(response['body'])
    assert body['count'] == 3


@mock_s3
@mock_dynamodb
def test_list_images_filter_by_user(s3_client, dynamodb_client, sample_image_data):
    """Test listing images filtered by user_id"""
    # Upload images for different users
    for i in range(3):
        upload_event = {
            'body': json.dumps({
                'user_id': f'user_{i % 2}',  # alternating users
                'filename': f'test_{i}.png',
                'content_type': 'image/png',
                'image_data': sample_image_data
            })
        }
        upload_handler(upload_event, None)

    # Filter by user_0
    event = {
        'queryStringParameters': {
            'user_id': 'user_0'
        }
    }
    response = handler(event, None)

    assert response['statusCode'] == 200

    body = json.loads(response['body'])
    assert body['count'] == 2  # 2 images for user_0
    for item in body['items']:
        assert item['user_id'] == 'user_0'


@mock_s3
@mock_dynamodb
def test_list_images_filter_by_tag(s3_client, dynamodb_client, sample_image_data):
    """Test listing images filtered by tag"""
    # Upload images with different tags
    upload_events = [
        {'tags': ['vacation', 'beach']},
        {'tags': ['vacation', 'mountain']},
        {'tags': ['work', 'office']}
    ]

    for i, tags_dict in enumerate(upload_events):
        event = {
            'body': json.dumps({
                'user_id': 'test_user',
                'filename': f'test_{i}.png',
                'content_type': 'image/png',
                'image_data': sample_image_data,
                'tags': tags_dict['tags']
            })
        }
        upload_handler(event, None)

    # Filter by 'vacation' tag
    event = {
        'queryStringParameters': {
            'tag': 'vacation'
        }
    }
    response = handler(event, None)

    assert response['statusCode'] == 200

    body = json.loads(response['body'])
    assert body['count'] == 2  # 2 images with 'vacation' tag
    for item in body['items']:
        assert 'vacation' in item['tags']


@mock_s3
@mock_dynamodb
def test_list_images_combined_filters(s3_client, dynamodb_client, sample_image_data):
    """Test listing images with multiple filters"""
    # Upload images
    upload_configs = [
        {'user_id': 'user_1', 'tags': ['vacation']},
        {'user_id': 'user_1', 'tags': ['work']},
        {'user_id': 'user_2', 'tags': ['vacation']},
    ]

    for i, config in enumerate(upload_configs):
        event = {
            'body': json.dumps({
                'user_id': config['user_id'],
                'filename': f'test_{i}.png',
                'content_type': 'image/png',
                'image_data': sample_image_data,
                'tags': config['tags']
            })
        }
        upload_handler(event, None)

    # Filter by user_1 AND vacation tag
    event = {
        'queryStringParameters': {
            'user_id': 'user_1',
            'tag': 'vacation'
        }
    }
    response = handler(event, None)

    assert response['statusCode'] == 200

    body = json.loads(response['body'])
    assert body['count'] == 1  # Only 1 image matches both filters
    assert body['items'][0]['user_id'] == 'user_1'
    assert 'vacation' in body['items'][0]['tags']


@mock_s3
@mock_dynamodb
def test_list_images_with_limit(s3_client, dynamodb_client, sample_image_data):
    """Test listing images with limit"""
    # Upload 5 images
    for i in range(5):
        event = {
            'body': json.dumps({
                'user_id': 'test_user',
                'filename': f'test_{i}.png',
                'content_type': 'image/png',
                'image_data': sample_image_data
            })
        }
        upload_handler(event, None)

    # Request with limit
    event = {
        'queryStringParameters': {
            'limit': '3'
        }
    }
    response = handler(event, None)

    assert response['statusCode'] == 200

    body = json.loads(response['body'])
    assert body['count'] <= 3
