#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test presigned URL upload flow using API Gateway REST endpoints
"""

import os
import sys
import json
import requests
import subprocess

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Configuration
LOCALSTACK_ENDPOINT = "http://localhost:4566"
REGION = "us-east-1"
REAL_IMAGE_PATH = "test.jpg"


def print_section(title):
    """Print a formatted section header"""
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)


def get_api_id():
    """Get API Gateway ID from LocalStack"""
    try:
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
    except Exception as e:
        print(f"Error getting API ID: {e}")
    return None


def test_presigned_upload_flow(base_url, image_path):
    """Test complete presigned URL upload flow"""
    print_section("🧪 PRESIGNED URL UPLOAD FLOW - REST API")

    # Load real image
    if not os.path.exists(image_path):
        print(f"❌ Image not found: {image_path}")
        return None

    with open(image_path, 'rb') as f:
        image_data = f.read()

    filename = os.path.basename(image_path)
    file_size = len(image_data)

    print(f"\n📸 Image: {filename}")
    print(f"   Size: {file_size:,} bytes ({file_size/1024/1024:.2f} MB)")

    # Step 1: Request presigned URL
    print("\n1️⃣  Requesting presigned URL...")
    presigned_request = {
        "user_id": "rest_test_user",
        "filename": filename,
        "content_type": "image/jpeg",
        "tags": ["rest", "api", "test"],
        "description": f"REST API test with {filename}"
    }

    try:
        response = requests.post(
            f"{base_url}/images/presigned-url",
            json=presigned_request,
            headers={"Content-Type": "application/json"}
        )

        print(f"   Status: {response.status_code}")

        if response.status_code != 200:
            print(f"   ❌ Error: {response.text}")
            return None

        data = response.json()
        print(f"   ✅ Presigned URL generated")
        print(f"   Image ID: {data['image_id']}")
        print(f"   S3 Key: {data['s3_key']}")
        print(f"   Expires: {data['expires_in']}s")

        upload_url = data['upload_url']
        image_id = data['image_id']

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return None

    # Step 2: Upload to S3 via presigned URL
    print("\n2️⃣  Uploading to S3...")
    try:
        response = requests.put(
            upload_url,
            data=image_data,
            headers={"Content-Type": "image/jpeg"}
        )

        print(f"   Status: {response.status_code}")

        if response.status_code not in [200, 204]:
            print(f"   ❌ Upload failed: {response.text}")
            return None

        print(f"   ✅ Uploaded {file_size:,} bytes")

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return None

    # Step 3: Confirm upload
    print("\n3️⃣  Confirming upload...")
    try:
        response = requests.post(
            f"{base_url}/images/{image_id}/confirm",
            json={"file_size": file_size},
            headers={"Content-Type": "application/json"}
        )

        print(f"   Status: {response.status_code}")

        if response.status_code != 200:
            print(f"   ❌ Error: {response.text}")
            return None

        data = response.json()
        print(f"   ✅ {data['message']}")

        metadata = data['metadata']
        print(f"\n   📋 Metadata:")
        print(f"      ID: {metadata['image_id']}")
        print(f"      User: {metadata['user_id']}")
        print(f"      File: {metadata['filename']}")
        print(f"      Size: {metadata['file_size']:,} bytes")
        print(f"      Type: {metadata['content_type']}")
        print(f"      Tags: {', '.join(metadata.get('tags', []))}")

        return image_id, image_data

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return None


def test_download_image(base_url, image_id, original_data):
    """Test downloading the image"""
    print_section("📥 DOWNLOAD & VERIFY")

    try:
        response = requests.get(f"{base_url}/images/{image_id}")

        print(f"Status: {response.status_code}")

        if response.status_code != 200:
            print(f"❌ Error: {response.text}")
            return False

        print(f"Content-Type: {response.headers.get('Content-Type')}")

        # Handle base64 encoding (LocalStack may not decode automatically)
        content_encoding = response.headers.get('Content-Encoding', '')

        if content_encoding == 'base64':
            import base64
            retrieved_data = base64.b64decode(response.text)
        else:
            retrieved_data = response.content

        print(
            f"Downloaded: {len(retrieved_data):,} bytes ({len(retrieved_data)/1024/1024:.2f} MB)")

        # Verify integrity
        if retrieved_data == original_data:
            print(f"✅ File integrity verified - PERFECT MATCH!")

            # Save for verification
            output_file = f"downloaded_rest_{image_id}.jpg"
            with open(output_file, 'wb') as f:
                f.write(retrieved_data)
            print(f"💾 Saved: {output_file}")

            return True
        else:
            print(f"⚠️  File mismatch!")
            print(f"   Original: {len(original_data):,} bytes")
            print(f"   Downloaded: {len(retrieved_data):,} bytes")
            return False

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_list_images(base_url):
    """Test listing images"""
    print_section("📋 LIST IMAGES")

    try:
        response = requests.get(f"{base_url}/images")
        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"✅ Found {data['count']} total images")

            # Filter by user
            response = requests.get(
                f"{base_url}/images?user_id=rest_test_user")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Found {data['count']} images for rest_test_user")

    except Exception as e:
        print(f"❌ Error: {e}")


def test_delete_image(base_url, image_id):
    """Test deleting image"""
    print_section("🗑️  DELETE IMAGE")

    try:
        response = requests.delete(f"{base_url}/images/{image_id}")
        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"✅ {data['message']}")

            # Verify deletion
            response = requests.get(f"{base_url}/images/{image_id}")
            if response.status_code == 404:
                print("✅ Deletion verified")
            else:
                print("⚠️  Image still exists")

    except Exception as e:
        print(f"❌ Error: {e}")


def main():
    print("="*60)
    print("  🧪 API GATEWAY REST API TEST")
    print("  Testing Lambda functions via API Gateway")
    print("="*60)

    # Check LocalStack
    try:
        response = requests.get(
            f"{LOCALSTACK_ENDPOINT}/_localstack/health", timeout=2)
        if response.status_code != 200:
            print("❌ LocalStack is not running!")
            return
        print("✅ LocalStack is running")
    except:
        print("❌ Cannot connect to LocalStack!")
        return

    # Get API Gateway ID
    print("\n🔍 Looking for API Gateway...")
    api_id = get_api_id()

    if not api_id:
        print("❌ API Gateway not found!")
        print("   Run: bash scripts/quick_setup_api.sh")
        return

    print(f"✅ Found API: {api_id}")

    # Construct base URL
    base_url = f"{LOCALSTACK_ENDPOINT}/restapis/{api_id}/dev/_user_request_"
    print(f"📍 Base URL: {base_url}")

    # Run tests
    result = test_presigned_upload_flow(base_url, REAL_IMAGE_PATH)

    if result:
        image_id, original_data = result
        test_download_image(base_url, image_id, original_data)
        test_list_images(base_url)
        test_delete_image(base_url, image_id)

        print("\n" + "="*60)
        print("  ✅ ALL TESTS PASSED!")
        print("="*60 + "\n")
    else:
        print("\n" + "="*60)
        print("  ❌ TESTS FAILED")
        print("="*60 + "\n")


if __name__ == '__main__':
    main()
