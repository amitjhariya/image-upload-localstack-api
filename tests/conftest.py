"""
Pytest configuration and fixtures
"""
import os
import boto3
import pytest
from moto import mock_s3, mock_dynamodb


@pytest.fixture(scope='function')
def aws_credentials():
    """Mock AWS credentials for testing"""
    os.environ['AWS_ACCESS_KEY_ID'] = 'testing'
    os.environ['AWS_SECRET_ACCESS_KEY'] = 'testing'
    os.environ['AWS_SECURITY_TOKEN'] = 'testing'
    os.environ['AWS_SESSION_TOKEN'] = 'testing'
    os.environ['AWS_REGION'] = 'us-east-1'
    os.environ['LOCALSTACK_ENDPOINT'] = ''  # Disable LocalStack for tests


@pytest.fixture(scope='function')
def s3_client(aws_credentials):
    """Create mock S3 client"""
    with mock_s3():
        client = boto3.client('s3', region_name='us-east-1')
        client.create_bucket(Bucket='image-storage-bucket')
        yield client


@pytest.fixture(scope='function')
def dynamodb_client(aws_credentials):
    """Create mock DynamoDB client"""
    with mock_dynamodb():
        client = boto3.client('dynamodb', region_name='us-east-1')

        # Create table
        client.create_table(
            TableName='ImageMetadata',
            KeySchema=[
                {'AttributeName': 'image_id', 'KeyType': 'HASH'}
            ],
            AttributeDefinitions=[
                {'AttributeName': 'image_id', 'AttributeType': 'S'},
                {'AttributeName': 'user_id', 'AttributeType': 'S'}
            ],
            GlobalSecondaryIndexes=[
                {
                    'IndexName': 'UserIdIndex',
                    'KeySchema': [
                        {'AttributeName': 'user_id', 'KeyType': 'HASH'}
                    ],
                    'Projection': {'ProjectionType': 'ALL'},
                    'ProvisionedThroughput': {
                        'ReadCapacityUnits': 5,
                        'WriteCapacityUnits': 5
                    }
                }
            ],
            ProvisionedThroughput={
                'ReadCapacityUnits': 5,
                'WriteCapacityUnits': 5
            }
        )
        yield client


@pytest.fixture(scope='function')
def dynamodb_resource(aws_credentials):
    """Create mock DynamoDB resource"""
    with mock_dynamodb():
        resource = boto3.resource('dynamodb', region_name='us-east-1')

        # Create table
        table = resource.create_table(
            TableName='ImageMetadata',
            KeySchema=[
                {'AttributeName': 'image_id', 'KeyType': 'HASH'}
            ],
            AttributeDefinitions=[
                {'AttributeName': 'image_id', 'AttributeType': 'S'},
                {'AttributeName': 'user_id', 'AttributeType': 'S'}
            ],
            GlobalSecondaryIndexes=[
                {
                    'IndexName': 'UserIdIndex',
                    'KeySchema': [
                        {'AttributeName': 'user_id', 'KeyType': 'HASH'}
                    ],
                    'Projection': {'ProjectionType': 'ALL'},
                    'ProvisionedThroughput': {
                        'ReadCapacityUnits': 5,
                        'WriteCapacityUnits': 5
                    }
                }
            ],
            ProvisionedThroughput={
                'ReadCapacityUnits': 5,
                'WriteCapacityUnits': 5
            }
        )
        yield resource


@pytest.fixture
def sample_image_data():
    """Sample base64 encoded image (1x1 red pixel PNG)"""
    return "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="


@pytest.fixture
def sample_upload_event(sample_image_data):
    """Sample upload event"""
    import json
    return {
        'body': json.dumps({
            'user_id': 'test_user',
            'filename': 'test.png',
            'content_type': 'image/png',
            'image_data': sample_image_data,
            'tags': ['test', 'sample'],
            'description': 'Test image'
        })
    }
