#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask API Server - Simulates API Gateway with Lambda integration
This provides REST API endpoints that call Lambda handlers directly
"""

import os
import sys
import json
from flask import Flask, request, jsonify, Response

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Set environment variables
os.environ['AWS_REGION'] = 'us-east-1'
os.environ['LOCALSTACK_ENDPOINT'] = 'http://localhost:4566'
os.environ['DYNAMODB_TABLE_NAME'] = 'ImageMetadata'
os.environ['S3_BUCKET_NAME'] = 'image-storage-bucket'

# Import Lambda handlers
from src.handlers import upload_image, list_images, get_image, delete_image

app = Flask(__name__)


def lambda_to_flask_response(lambda_response):
    """Convert Lambda response to Flask response"""
    status_code = lambda_response.get('statusCode', 200)
    headers = lambda_response.get('headers', {})
    body = lambda_response.get('body', '{}')
    is_base64 = lambda_response.get('isBase64Encoded', False)

    if is_base64:
        import base64
        binary_data = base64.b64decode(body)
        return Response(
            binary_data,
            status=status_code,
            headers=headers
        )
    else:
        return Response(
            body,
            status=status_code,
            headers=headers,
            content_type=headers.get('Content-Type', 'application/json')
        )


@app.route('/images', methods=['POST'])
def upload():
    """POST /images - Upload image"""
    event = {
        'body': json.dumps(request.get_json())
    }
    response = upload_image.handler(event, None)
    return lambda_to_flask_response(response)


@app.route('/images', methods=['GET'])
def list():
    """GET /images - List images with filters"""
    event = {
        'queryStringParameters': dict(request.args) if request.args else None
    }
    response = list_images.handler(event, None)
    return lambda_to_flask_response(response)


@app.route('/images/<image_id>', methods=['GET'])
def get(image_id):
    """GET /images/{image_id} - Get/download image"""
    event = {
        'pathParameters': {
            'image_id': image_id
        }
    }
    response = get_image.handler(event, None)
    return lambda_to_flask_response(response)


@app.route('/images/<image_id>', methods=['DELETE'])
def delete(image_id):
    """DELETE /images/{image_id} - Delete image"""
    event = {
        'pathParameters': {
            'image_id': image_id
        }
    }
    response = delete_image.handler(event, None)
    return lambda_to_flask_response(response)


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'Image Service API',
        'localstack': 'http://localhost:4566'
    })


@app.route('/', methods=['GET'])
def home():
    """API documentation"""
    return jsonify({
        'service': 'Image Service API',
        'version': '1.0',
        'endpoints': {
            'POST /images': 'Upload image with metadata',
            'GET /images': 'List images (supports ?user_id= and ?tag= filters)',
            'GET /images/{image_id}': 'Get/download specific image',
            'DELETE /images/{image_id}': 'Delete specific image',
            'GET /health': 'Health check'
        },
        'documentation': 'See README.md for full API documentation'
    })


if __name__ == '__main__':
    print("\n" + "="*60)
    print("  🚀 IMAGE SERVICE API SERVER")
    print("="*60)
    print("\n📋 Starting Flask API server...")
    print("   This simulates API Gateway + Lambda integration")
    print("\n🌐 API Endpoints:")
    print("   POST   http://localhost:5000/images")
    print("   GET    http://localhost:5000/images")
    print("   GET    http://localhost:5000/images/{image_id}")
    print("   DELETE http://localhost:5000/images/{image_id}")
    print("\n✅ Server starting on http://localhost:5000")
    print("   Press Ctrl+C to stop")
    print("="*60 + "\n")

    app.run(host='0.0.0.0', port=5000, debug=True)
