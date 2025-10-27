#!/usr/bin/env python3
"""
Deploy Lambda functions to LocalStack
This replaces deploy_lambda_manual.sh which requires 'zip' command
"""
import os
import sys
import zipfile
import boto3
import subprocess

# Configuration
ENDPOINT = "http://localhost:4566"
REGION = "us-east-1"
ROLE_ARN = "arn:aws:iam::000000000000:role/lambda-execution-role"

LAMBDA_FUNCTIONS = [
    {
        "name": "upload-image",
        "handler": "src.handlers.upload_image.handler",
        "description": "Upload image with metadata"
    },
    {
        "name": "get-image",
        "handler": "src.handlers.get_image.handler",
        "description": "Get/download image"
    },
    {
        "name": "list-images",
        "handler": "src.handlers.list_images.handler",
        "description": "List images with filtering"
    },
    {
        "name": "delete-image",
        "handler": "src.handlers.delete_image.handler",
        "description": "Delete image and metadata"
    },
    {
        "name": "generate-presigned-url",
        "handler": "src.handlers.generate_presigned_url.handler",
        "description": "Generate presigned URL for uploads"
    },
    {
        "name": "confirm-upload",
        "handler": "src.handlers.confirm_upload.handler",
        "description": "Confirm image upload and update metadata"
    }
]


def create_deployment_package():
    """Create Lambda deployment package"""
    print("\n" + "="*60)
    print("  CREATING DEPLOYMENT PACKAGE")
    print("="*60 + "\n")

    zip_path = "lambda.zip"

    # Remove old zip if exists
    if os.path.exists(zip_path):
        os.remove(zip_path)

    # Create zip file
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        # Add all Python files from src directory
        for root, dirs, files in os.walk('src'):
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path)
                    zf.write(file_path, arcname)
                    print(f"  ✓ Added: {arcname}")

    print(f"\n✅ Deployment package created: {zip_path}\n")
    return zip_path


def ensure_iam_role():
    """Ensure IAM role exists"""
    print("Checking IAM role...")

    iam_client = boto3.client(
        'iam',
        endpoint_url=ENDPOINT,
        region_name=REGION,
        aws_access_key_id='test',
        aws_secret_access_key='test'
    )

    try:
        iam_client.get_role(RoleName='lambda-execution-role')
        print("✅ IAM role exists\n")
    except:
        print("Creating IAM role...")
        iam_client.create_role(
            RoleName='lambda-execution-role',
            AssumeRolePolicyDocument="""{
                "Version": "2012-10-17",
                "Statement": [{
                    "Effect": "Allow",
                    "Principal": {"Service": "lambda.amazonaws.com"},
                    "Action": "sts:AssumeRole"
                }]
            }"""
        )
        print("✅ IAM role created\n")


def deploy_lambda_function(func_config, zip_path):
    """Deploy or update a Lambda function"""
    lambda_client = boto3.client(
        'lambda',
        endpoint_url=ENDPOINT,
        region_name=REGION,
        aws_access_key_id='test',
        aws_secret_access_key='test'
    )

    # Read zip file
    with open(zip_path, 'rb') as f:
        zip_content = f.read()

    # Check if function exists
    try:
        lambda_client.get_function(FunctionName=func_config['name'])
        exists = True
    except:
        exists = False

    if exists:
        # Update existing function
        print(f"  Updating {func_config['name']}...")
        lambda_client.update_function_code(
            FunctionName=func_config['name'],
            ZipFile=zip_content
        )
    else:
        # Create new function
        print(f"  Creating {func_config['name']}...")
        lambda_client.create_function(
            FunctionName=func_config['name'],
            Runtime='python3.9',
            Role=ROLE_ARN,
            Handler=func_config['handler'],
            Code={'ZipFile': zip_content},
            Description=func_config['description'],
            Timeout=30,
            MemorySize=256,
            Environment={
                'Variables': {
                    'AWS_REGION': REGION,
                    'LOCALSTACK_ENDPOINT': ENDPOINT,
                    'DYNAMODB_TABLE_NAME': 'ImageMetadata',
                    'S3_BUCKET_NAME': 'image-storage-bucket'
                }
            }
        )

    print(f"  ✅ {func_config['name']}")


def main():
    """Main function"""
    print("="*60)
    print("  DEPLOYING LAMBDA FUNCTIONS TO LOCALSTACK")
    print("="*60)

    # Ensure we're in the project root
    if not os.path.exists('src'):
        print("❌ Error: Must run from project root directory")
        print("   Expected to find 'src' directory")
        sys.exit(1)

    # Create deployment package
    zip_path = create_deployment_package()

    # Ensure IAM role exists
    ensure_iam_role()

    # Deploy all Lambda functions
    print("="*60)
    print("  DEPLOYING FUNCTIONS")
    print("="*60 + "\n")

    success_count = 0
    for func in LAMBDA_FUNCTIONS:
        try:
            deploy_lambda_function(func, zip_path)
            success_count += 1
        except Exception as e:
            print(f"  ❌ Error deploying {func['name']}: {e}")

    # Cleanup
    if os.path.exists(zip_path):
        os.remove(zip_path)
        print(f"\n🗑️  Cleaned up: {zip_path}")

    print("\n" + "="*60)
    print(f"  ✅ DEPLOYED {success_count}/{len(LAMBDA_FUNCTIONS)} FUNCTIONS")
    print("="*60 + "\n")

    if success_count == len(LAMBDA_FUNCTIONS):
        print("All Lambda functions deployed successfully!")
        print("\nNext steps:")
        print("  1. Run: bash scripts/quick_setup_api.sh")
        print("  2. Test: python scripts/test_presigned_upload.py")
    else:
        print("⚠️  Some functions failed to deploy. Check errors above.")
        sys.exit(1)


if __name__ == '__main__':
    main()
