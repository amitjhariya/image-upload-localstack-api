import boto3
from typing import Any
from src.config import Config


class AWSClients:
    """Factory class for creating AWS service clients"""

    @staticmethod
    def get_s3_client() -> Any:
        """Get S3 client configured for LocalStack or AWS"""
        if Config.is_local():
            return boto3.client(
                's3',
                endpoint_url=Config.LOCALSTACK_ENDPOINT,
                region_name=Config.AWS_REGION,
                aws_access_key_id='test',
                aws_secret_access_key='test'
            )
        return boto3.client('s3', region_name=Config.AWS_REGION)

    @staticmethod
    def get_dynamodb_client() -> Any:
        """Get DynamoDB client configured for LocalStack or AWS"""
        if Config.is_local():
            return boto3.client(
                'dynamodb',
                endpoint_url=Config.LOCALSTACK_ENDPOINT,
                region_name=Config.AWS_REGION,
                aws_access_key_id='test',
                aws_secret_access_key='test'
            )
        return boto3.client('dynamodb', region_name=Config.AWS_REGION)

    @staticmethod
    def get_dynamodb_resource() -> Any:
        """Get DynamoDB resource configured for LocalStack or AWS"""
        if Config.is_local():
            return boto3.resource(
                'dynamodb',
                endpoint_url=Config.LOCALSTACK_ENDPOINT,
                region_name=Config.AWS_REGION,
                aws_access_key_id='test',
                aws_secret_access_key='test'
            )
        return boto3.resource('dynamodb', region_name=Config.AWS_REGION)


# Convenience functions for backward compatibility and easier imports
def get_s3_client() -> Any:
    """Get S3 client configured for LocalStack or AWS"""
    return AWSClients.get_s3_client()


def get_dynamodb_client() -> Any:
    """Get DynamoDB client configured for LocalStack or AWS"""
    return AWSClients.get_dynamodb_client()


def get_dynamodb_resource() -> Any:
    """Get DynamoDB resource configured for LocalStack or AWS"""
    return AWSClients.get_dynamodb_resource()
