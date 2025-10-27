"""
Unit tests for models
"""
import pytest
from src.models import ImageMetadata


def test_image_metadata_creation():
    """Test creating ImageMetadata object"""
    metadata = ImageMetadata(
        user_id='user123',
        filename='test.jpg',
        file_size=1024,
        content_type='image/jpeg'
    )

    assert metadata.user_id == 'user123'
    assert metadata.filename == 'test.jpg'
    assert metadata.file_size == 1024
    assert metadata.content_type == 'image/jpeg'
    assert metadata.image_id is not None
    assert metadata.created_at is not None


def test_image_metadata_with_tags():
    """Test ImageMetadata with tags"""
    metadata = ImageMetadata(
        user_id='user123',
        filename='test.jpg',
        file_size=1024,
        content_type='image/jpeg',
        tags=['vacation', 'beach']
    )

    assert metadata.tags == ['vacation', 'beach']


def test_image_metadata_to_dynamodb_item():
    """Test converting to DynamoDB item format"""
    metadata = ImageMetadata(
        user_id='user123',
        filename='test.jpg',
        file_size=1024,
        content_type='image/jpeg',
        tags=['test']
    )

    item = metadata.to_dynamodb_item()

    assert item['image_id']['S'] == metadata.image_id
    assert item['user_id']['S'] == 'user123'
    assert item['filename']['S'] == 'test.jpg'
    assert item['file_size']['N'] == '1024'
    assert item['content_type']['S'] == 'image/jpeg'
    assert 'test' in item['tags']['SS']


def test_image_metadata_from_dynamodb_item():
    """Test creating from DynamoDB item"""
    dynamodb_item = {
        'image_id': {'S': 'test-id-123'},
        'user_id': {'S': 'user123'},
        'filename': {'S': 'test.jpg'},
        'file_size': {'N': '1024'},
        'content_type': {'S': 'image/jpeg'},
        'tags': {'SS': ['test', 'sample']},
        'description': {'S': 'Test image'},
        's3_key': {'S': 'images/test-id-123/test.jpg'},
        'created_at': {'S': '2023-01-01T00:00:00'},
        'updated_at': {'S': '2023-01-01T00:00:00'}
    }

    metadata = ImageMetadata.from_dynamodb_item(dynamodb_item)

    assert metadata.image_id == 'test-id-123'
    assert metadata.user_id == 'user123'
    assert metadata.filename == 'test.jpg'
    assert metadata.file_size == 1024
    assert metadata.content_type == 'image/jpeg'
    assert set(metadata.tags) == {'test', 'sample'}


def test_image_metadata_to_dict():
    """Test converting to dictionary"""
    metadata = ImageMetadata(
        user_id='user123',
        filename='test.jpg',
        file_size=1024,
        content_type='image/jpeg',
        tags=['test'],
        description='Test image'
    )

    result = metadata.to_dict()

    assert result['user_id'] == 'user123'
    assert result['filename'] == 'test.jpg'
    assert result['file_size'] == 1024
    assert result['tags'] == ['test']
    assert result['description'] == 'Test image'


def test_image_metadata_s3_key_generation():
    """Test S3 key generation"""
    metadata = ImageMetadata(
        user_id='user123',
        filename='test.jpg',
        file_size=1024,
        content_type='image/jpeg'
    )

    assert metadata.s3_key.startswith('images/')
    assert metadata.image_id in metadata.s3_key
    assert 'test.jpg' in metadata.s3_key
