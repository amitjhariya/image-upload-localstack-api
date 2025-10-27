#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for presigned URL upload flow
"""

import os
import sys
import json
import requests
import base64
from datetime import datetime

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# API Configuration
LOCALSTACK_ENDPOINT = "http://localhost:4566"
REGION = "us-east-1"

# Sample test image (1x1 red PNG)
TEST_IMAGE_BASE64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="

# Real image file path
REAL_IMAGE_PATH = "upload.jpg"


def print_section(title):
    """Print a formatted section header"""
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)


def test_presigned_upload_with_api_gateway(api_id, base_url, use_real_image=False):
    """Test presigned URL upload flow through API Gateway"""
    print_section("🧪 TESTING PRESIGNED URL UPLOAD FLOW")

    # Determine which image to use
    if use_real_image and os.path.exists(REAL_IMAGE_PATH):
        print(f"\n📸 Using real image: {REAL_IMAGE_PATH}")
        with open(REAL_IMAGE_PATH, 'rb') as f:
            image_data = f.read()
        filename = os.path.basename(REAL_IMAGE_PATH)
        content_type = "image/jpeg"
        print(
            f"   File size: {len(image_data):,} bytes ({len(image_data)/1024/1024:.2f} MB)")
    else:
        print("\n📸 Using test image (1x1 PNG)")
        image_data = base64.b64decode(TEST_IMAGE_BASE64)
        filename = "test-image.png"
        content_type = "image/png"
        print(f"   File size: {len(image_data)} bytes")

    # Step 1: Request presigned URL
    print("\n1️⃣  Requesting presigned URL...")

    presigned_request = {
        "user_id": "test_user_123",
        "filename": filename,
        "content_type": content_type,
        "tags": ["test", "presigned", "secure"],
        "description": f"Test image uploaded via presigned URL: {filename}"
    }

    try:
        response = requests.post(
            f"{base_url}/images/presigned-url",
            json=presigned_request,
            headers={"Content-Type": "application/json"}
        )

        print(f"   Status Code: {response.status_code}")

        if response.status_code != 200:
            print(f"   ❌ Error: {response.text}")
            return None, None

        presigned_data = response.json()
        print(f"   ✅ Presigned URL generated!")
        print(f"   Image ID: {presigned_data['image_id']}")
        print(f"   S3 Key: {presigned_data['s3_key']}")
        print(f"   Expires in: {presigned_data['expires_in']} seconds")

        upload_url = presigned_data['upload_url']
        image_id = presigned_data['image_id']

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return None, None

    # Step 2: Upload image directly to S3 using presigned URL
    print("\n2️⃣  Uploading image to S3...")

    try:
        response = requests.put(
            upload_url,
            data=image_data,
            headers={"Content-Type": content_type}
        )

        print(f"   Status Code: {response.status_code}")

        if response.status_code not in [200, 204]:
            print(f"   ❌ Upload failed: {response.text}")
            return None, None

        print(f"   ✅ Image uploaded to S3!")
        file_size = len(image_data)
        print(f"   File size: {file_size:,} bytes")

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return None, None

    # Step 3: Confirm upload
    print("\n3️⃣  Confirming upload...")

    confirm_request = {
        "file_size": file_size
    }

    try:
        response = requests.post(
            f"{base_url}/images/{image_id}/confirm",
            json=confirm_request,
            headers={"Content-Type": "application/json"}
        )

        print(f"   Status Code: {response.status_code}")

        if response.status_code != 200:
            print(f"   ❌ Error: {response.text}")
            return None, None

        confirm_data = response.json()
        print(f"   ✅ Upload confirmed!")
        print(f"   Message: {confirm_data['message']}")

        metadata = confirm_data['metadata']
        print(f"\n   📋 Image Metadata:")
        print(f"      Image ID: {metadata['image_id']}")
        print(f"      User ID: {metadata['user_id']}")
        print(f"      Filename: {metadata['filename']}")
        print(f"      File Size: {metadata['file_size']:,} bytes")
        print(f"      Content Type: {metadata['content_type']}")
        print(f"      Tags: {', '.join(metadata.get('tags', []))}")
        print(f"      Created: {metadata['created_at']}")

        return image_id, image_data

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return None, None


def test_retrieve_uploaded_image(api_id, base_url, image_id, original_data=None):
    """Test retrieving the uploaded image"""
    print_section("📥 TESTING IMAGE RETRIEVAL")

    try:
        response = requests.get(f"{base_url}/images/{image_id}")

        print(f"Status Code: {response.status_code}")

        if response.status_code != 200:
            print(f"❌ Error: {response.text}")
            return False

        print(f"✅ Image retrieved successfully!")
        print(f"Content-Type: {response.headers.get('Content-Type')}")

        # Handle both binary and base64-encoded responses
        # LocalStack may not decode base64 automatically like real API Gateway
        content_encoding = response.headers.get('Content-Encoding', '')

        if content_encoding == 'base64' or response.headers.get('Content-Type') == 'application/json':
            # Response is base64-encoded, need to decode
            try:
                # Try to parse as JSON first (some implementations return JSON with base64 body)
                json_data = response.json()
                if 'body' in json_data:
                    retrieved_data = base64.b64decode(json_data['body'])
                else:
                    # Assume the response text itself is base64
                    retrieved_data = base64.b64decode(response.text)
            except:
                # If not JSON, assume response text is base64-encoded
                retrieved_data = base64.b64decode(response.text)
        else:
            # Response is already binary
            retrieved_data = response.content

        print(
            f"Content-Length: {len(retrieved_data):,} bytes ({len(retrieved_data)/1024/1024:.2f} MB)")

        # Verify image data matches original
        if original_data is None:
            original_data = base64.b64decode(TEST_IMAGE_BASE64)

        if retrieved_data == original_data:
            print(f"✅ Downloaded image matches original perfectly!")
            print(f"   Size: {len(retrieved_data):,} bytes")

            # Save the downloaded file for verification
            downloaded_filename = f"downloaded_{image_id}.jpg"
            with open(downloaded_filename, 'wb') as f:
                f.write(retrieved_data)
            print(f"   💾 Saved to: {downloaded_filename}")
        else:
            print(f"⚠️  Downloaded image differs from original!")
            print(f"   Original size: {len(original_data):,} bytes")
            print(f"   Retrieved size: {len(retrieved_data):,} bytes")
            print(
                f"   Difference: {abs(len(original_data) - len(retrieved_data)):,} bytes")

        return True

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_list_images(api_id, base_url):
    """Test listing images"""
    print_section("📋 TESTING IMAGE LISTING")

    try:
        # List all images
        response = requests.get(f"{base_url}/images")

        print(f"Status Code: {response.status_code}")

        if response.status_code != 200:
            print(f"❌ Error: {response.text}")
            return False

        data = response.json()
        print(f"✅ Found {data['count']} image(s)")

        for img in data['images']:
            print(f"\n   • {img['filename']}")
            print(f"     ID: {img['image_id']}")
            print(f"     User: {img['user_id']}")
            print(f"     Size: {img['file_size']} bytes")

        # Test filtering by user
        print("\n🔍 Filtering by user_id=test_user_123...")
        response = requests.get(f"{base_url}/images?user_id=test_user_123")

        if response.status_code == 200:
            data = response.json()
            print(f"✅ Found {data['count']} image(s) for user")

        return True

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_delete_image(api_id, base_url, image_id):
    """Test deleting an image"""
    print_section("🗑️  TESTING IMAGE DELETION")

    try:
        response = requests.delete(f"{base_url}/images/{image_id}")

        print(f"Status Code: {response.status_code}")

        if response.status_code != 200:
            print(f"❌ Error: {response.text}")
            return False

        data = response.json()
        print(f"✅ Image deleted successfully!")
        print(f"Message: {data['message']}")

        # Verify deletion
        print("\n🔍 Verifying deletion...")
        response = requests.get(f"{base_url}/images/{image_id}")

        if response.status_code == 404:
            print("✅ Image no longer exists (confirmed)")
            return True
        else:
            print("⚠️  Image still exists!")
            return False

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def get_api_id():
    """Get API Gateway ID from LocalStack"""
    try:
        import subprocess
        cmd = [
            "aws", "--endpoint-url", LOCALSTACK_ENDPOINT,
            "apigateway", "get-rest-apis",
            "--region", REGION
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            data = json.loads(result.stdout)
            if data.get('items'):
                return data['items'][0]['id']
    except:
        pass
    return None


def main():
    """Main test function"""
    print("="*60)
    print("  🧪 PRESIGNED URL UPLOAD FLOW TEST")
    print("="*60)

    # Check if LocalStack is running
    try:
        response = requests.get(f"{LOCALSTACK_ENDPOINT}/_localstack/health")
        if response.status_code != 200:
            print("❌ LocalStack is not running!")
            return
    except:
        print("❌ Cannot connect to LocalStack!")
        return

    print("✅ LocalStack is running")

    # Get API Gateway ID
    print("\n🔍 Looking for API Gateway...")
    api_id = get_api_id()

    if not api_id:
        print("❌ API Gateway not found!")
        print("   Please run: python scripts/setup_api_gateway.py")
        return

    print(f"✅ Found API Gateway: {api_id}")

    # Construct base URL
    base_url = f"{LOCALSTACK_ENDPOINT}/restapis/{api_id}/dev/_user_request_"
    print(f"📍 Base URL: {base_url}")

    # Check if real image exists
    use_real_image = os.path.exists(REAL_IMAGE_PATH)

    # Run tests
    image_id, original_data = test_presigned_upload_with_api_gateway(
        api_id, base_url, use_real_image)

    if image_id:
        test_retrieve_uploaded_image(api_id, base_url, image_id, original_data)
        test_list_images(api_id, base_url)
        test_delete_image(api_id, base_url, image_id)

        print("\n" + "="*60)
        print("  ✅ ALL TESTS COMPLETED!")
        print("="*60)
    else:
        print("\n" + "="*60)
        print("  ❌ TESTS FAILED")
        print("="*60)


if __name__ == '__main__':
    main()
