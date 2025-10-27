"""
Unit tests for utility functions
"""
import json
import base64
import pytest
from src.utils import (
    create_response,
    create_binary_response,
    parse_event_body,
    validate_image_content_type,
    extract_query_params,
    extract_path_params
)


def test_create_response():
    """Test creating standard response"""
    response = create_response(200, {'message': 'success'})

    assert response['statusCode'] == 200
    assert 'headers' in response
    assert 'Access-Control-Allow-Origin' in response['headers']

    body = json.loads(response['body'])
    assert body['message'] == 'success'


def test_create_response_with_custom_headers():
    """Test creating response with custom headers"""
    custom_headers = {'X-Custom-Header': 'value'}
    response = create_response(200, {'data': 'test'}, headers=custom_headers)

    assert response['headers']['X-Custom-Header'] == 'value'
    assert response['headers']['Content-Type'] == 'application/json'


def test_create_binary_response():
    """Test creating binary response"""
    data = b'binary data'
    response = create_binary_response(200, data, 'image/png')

    assert response['statusCode'] == 200
    assert response['headers']['Content-Type'] == 'image/png'
    assert response['isBase64Encoded'] is True
    assert response['body'] == base64.b64encode(data).decode('utf-8')


def test_parse_event_body_json():
    """Test parsing JSON event body"""
    event = {
        'body': json.dumps({'key': 'value'})
    }

    body, success = parse_event_body(event)

    assert success is True
    assert body['key'] == 'value'


def test_parse_event_body_base64():
    """Test parsing base64 encoded event body"""
    data = json.dumps({'key': 'value'})
    encoded = base64.b64encode(data.encode('utf-8')).decode('utf-8')

    event = {
        'body': encoded,
        'isBase64Encoded': True
    }

    body, success = parse_event_body(event)

    assert success is True
    assert body['key'] == 'value'


def test_parse_event_body_invalid():
    """Test parsing invalid event body"""
    event = {
        'body': 'not valid json'
    }

    body, success = parse_event_body(event)

    assert success is False
    assert 'error' in body


def test_validate_image_content_type_valid():
    """Test validating valid image content types"""
    valid_types = [
        'image/jpeg',
        'image/jpg',
        'image/png',
        'image/gif',
        'image/webp',
        'image/bmp'
    ]

    for content_type in valid_types:
        assert validate_image_content_type(content_type) is True


def test_validate_image_content_type_invalid():
    """Test validating invalid content types"""
    invalid_types = [
        'text/plain',
        'application/pdf',
        'video/mp4',
        'audio/mp3'
    ]

    for content_type in invalid_types:
        assert validate_image_content_type(content_type) is False


def test_validate_image_content_type_case_insensitive():
    """Test that content type validation is case insensitive"""
    assert validate_image_content_type('IMAGE/JPEG') is True
    assert validate_image_content_type('Image/Png') is True


def test_extract_query_params():
    """Test extracting query parameters"""
    event = {
        'queryStringParameters': {
            'user_id': 'user123',
            'tag': 'vacation'
        }
    }

    params = extract_query_params(event)

    assert params['user_id'] == 'user123'
    assert params['tag'] == 'vacation'


def test_extract_query_params_none():
    """Test extracting query parameters when none present"""
    event = {
        'queryStringParameters': None
    }

    params = extract_query_params(event)

    assert params == {}


def test_extract_path_params():
    """Test extracting path parameters"""
    event = {
        'pathParameters': {
            'image_id': 'img123'
        }
    }

    params = extract_path_params(event)

    assert params['image_id'] == 'img123'


def test_extract_path_params_none():
    """Test extracting path parameters when none present"""
    event = {
        'pathParameters': None
    }

    params = extract_path_params(event)

    assert params == {}
