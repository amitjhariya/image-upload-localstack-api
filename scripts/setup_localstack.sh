#!/bin/bash

# LocalStack setup script for image service
# This script creates all necessary AWS resources in LocalStack

set -e

# Configuration
REGION="us-east-1"
ENDPOINT="http://localhost:4566"
TABLE_NAME="ImageMetadata"
BUCKET_NAME="image-storage-bucket"

echo "Setting up LocalStack environment..."

# Wait for LocalStack to be ready
echo "Waiting for LocalStack to be ready..."
until curl -s "$ENDPOINT/_localstack/health" > /dev/null 2>&1; do
    echo "Waiting for LocalStack..."
    sleep 2
done
echo "LocalStack is ready!"

# Create S3 bucket
echo "Creating S3 bucket: $BUCKET_NAME"
aws --endpoint-url=$ENDPOINT s3 mb s3://$BUCKET_NAME --region $REGION || echo "Bucket already exists"

# Enable S3 versioning (optional)
aws --endpoint-url=$ENDPOINT s3api put-bucket-versioning \
    --bucket $BUCKET_NAME \
    --versioning-configuration Status=Enabled \
    --region $REGION

# Create DynamoDB table
echo "Creating DynamoDB table: $TABLE_NAME"
aws --endpoint-url=$ENDPOINT dynamodb create-table \
    --table-name $TABLE_NAME \
    --attribute-definitions \
        AttributeName=image_id,AttributeType=S \
        AttributeName=user_id,AttributeType=S \
    --key-schema \
        AttributeName=image_id,KeyType=HASH \
    --global-secondary-indexes \
        "[
            {
                \"IndexName\": \"UserIdIndex\",
                \"KeySchema\": [{\"AttributeName\":\"user_id\",\"KeyType\":\"HASH\"}],
                \"Projection\":{\"ProjectionType\":\"ALL\"},
                \"ProvisionedThroughput\": {\"ReadCapacityUnits\": 5, \"WriteCapacityUnits\": 5}
            }
        ]" \
    --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5 \
    --region $REGION 2>/dev/null || echo "Table already exists"

# Wait for table to be active
echo "Waiting for DynamoDB table to be active..."
aws --endpoint-url=$ENDPOINT dynamodb wait table-exists --table-name $TABLE_NAME --region $REGION

echo "LocalStack setup completed successfully!"
echo ""
echo "Resources created:"
echo "  - S3 Bucket: $BUCKET_NAME"
echo "  - DynamoDB Table: $TABLE_NAME"
echo ""
echo "You can now test the Lambda functions locally."
