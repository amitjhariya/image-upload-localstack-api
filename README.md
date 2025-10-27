# Image Service API

A serverless image storage and retrieval service built with AWS Lambda, S3, DynamoDB, and API Gateway. Supports secure presigned URL uploads for handling large files without Lambda size limitations.

## Features

- **Presigned URL Uploads**: Secure, direct-to-S3 uploads without Lambda payload limits
- **Image Management**: Upload, list, retrieve, and delete images
- **Metadata Storage**: Track image metadata in DynamoDB (user, tags, timestamps)
- **REST API**: Clean API Gateway integration with Lambda functions
- **LocalStack Support**: Full local development environment

## Architecture

```
Client → API Gateway → Lambda → S3/DynamoDB
                     ↓
                Presigned URL → Direct S3 Upload
```

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.8+
- AWS CLI
- Git Bash (Windows) or standard terminal (Mac/Linux)

### Setup

```bash
# Clone and navigate to project
cd monty-cloud

# Start LocalStack
docker compose up -d

# Wait for LocalStack to initialize
sleep 5

# Setup AWS resources (S3 bucket and DynamoDB table)
bash scripts/setup_localstack.sh

# Deploy Lambda functions
python scripts/deploy_lambda.py

# Setup API Gateway
bash scripts/quick_setup_api.sh
```

### Testing

Run the automated test suite:

```bash
python scripts/test_rest_api_presigned.py
```

This will test the complete workflow with a real image file.

## API Documentation

Base URL: `http://localhost:4566/restapis/{api-id}/dev/_user_request_`

### Endpoints

#### 1. Generate Presigned URL

```http
POST /images/presigned-url
```

Request:
```json
{
  "user_id": "user123",
  "filename": "photo.jpg",
  "content_type": "image/jpeg",
  "tags": ["vacation", "2024"],
  "description": "Summer vacation photo"
}
```

Response:
```json
{
  "image_id": "uuid",
  "upload_url": "https://s3.amazonaws.com/...",
  "s3_key": "images/uuid/photo.jpg",
  "expires_in": 3600
}
```

#### 2. Upload to S3

```http
PUT {upload_url}
Content-Type: image/jpeg

[Binary image data]
```

#### 3. Confirm Upload

```http
POST /images/{image_id}/confirm
```

Request:
```json
{
  "file_size": 2501403
}
```

#### 4. List Images

```http
GET /images
GET /images?user_id=user123
GET /images?tag=vacation
```

#### 5. Download Image

```http
GET /images/{image_id}
```

Returns binary image data.

#### 6. Delete Image

```http
DELETE /images/{image_id}
```

## Usage Examples

### Using Python Script

```python
import requests

# Get API ID
api_id = "your-api-id"
base_url = f"http://localhost:4566/restapis/{api_id}/dev/_user_request_"

# Request presigned URL
response = requests.post(f"{base_url}/images/presigned-url", json={
    "user_id": "demo",
    "filename": "test.jpg",
    "content_type": "image/jpeg"
})
data = response.json()

# Upload file
with open("test.jpg", "rb") as f:
    requests.put(data["upload_url"], data=f.read(),
                 headers={"Content-Type": "image/jpeg"})

# Confirm upload
requests.post(f"{base_url}/images/{data['image_id']}/confirm",
              json={"file_size": os.path.getsize("test.jpg")})
```

### Using cURL

```bash
# Get your API ID
export API_ID=$(aws --endpoint-url=http://localhost:4566 apigateway get-rest-apis --region us-east-1 --query 'items[0].id' --output text)
export BASE_URL="http://localhost:4566/restapis/$API_ID/dev/_user_request_"

# Request presigned URL
curl -X POST "$BASE_URL/images/presigned-url" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "demo",
    "filename": "test.jpg",
    "content_type": "image/jpeg"
  }'

# Upload to S3 (use the upload_url from response)
curl -X PUT "UPLOAD_URL_HERE" \
  -H "Content-Type: image/jpeg" \
  --data-binary @test.jpg

# Confirm upload
curl -X POST "$BASE_URL/images/IMAGE_ID/confirm" \
  -H "Content-Type: application/json" \
  -d '{"file_size": 12345}'

# List images
curl "$BASE_URL/images"

# Download image
curl "$BASE_URL/images/IMAGE_ID" -o downloaded.jpg

# Delete image
curl -X DELETE "$BASE_URL/images/IMAGE_ID"
```

### Using Postman

1. Import the collection from `postman/Image-Service-API.postman_collection.json`
2. Set environment variables:
   - `api_id`: Your API Gateway ID
   - `base_url`: `http://localhost:4566/restapis/{{api_id}}/dev/_user_request_`
3. Run the requests in order

See [Postman Guide](docs/POSTMAN.md) for detailed instructions.

## Project Structure

```
.
├── src/
│   ├── handlers/          # Lambda function handlers
│   │   ├── generate_presigned_url.py
│   │   ├── confirm_upload.py
│   │   ├── list_images.py
│   │   ├── get_image.py
│   │   └── delete_image.py
│   ├── models.py          # Data models
│   ├── utils.py           # Helper functions
│   ├── config.py          # Configuration
│   └── aws_clients.py     # AWS client management
├── scripts/
│   ├── deploy_lambda.py              # Deploy Lambda functions
│   ├── setup_localstack.sh           # Setup S3 and DynamoDB
│   ├── quick_setup_api.sh            # Setup API Gateway
│   ├── test_rest_api_presigned.py    # Test suite
│   └── test_presigned_upload.py      # Alternative test
├── tests/                 # Unit tests
├── docker-compose.yml     # LocalStack setup
└── README.md

```

## Development

### Running Tests

```bash
# Run all tests
python -m pytest tests/

# Run specific test
python -m pytest tests/test_upload_image.py -v

# Integration tests
python scripts/test_rest_api_presigned.py
```

### Local Development Commands

```bash
# View LocalStack logs
docker logs montycloud-localstack-1 -f

# List S3 objects
aws --endpoint-url=http://localhost:4566 s3 ls s3://image-storage-bucket --recursive

# Scan DynamoDB
aws --endpoint-url=http://localhost:4566 dynamodb scan --table-name ImageMetadata --region us-east-1

# Restart everything
docker compose restart
```

### Cleanup

```bash
# Stop containers
docker compose down

# Remove all data
docker compose down
docker volume rm montycloud_localstack-data
```

## Deployment to AWS

This application is designed for AWS Lambda deployment:

1. Package Lambda functions with dependencies
2. Upload to S3 or deploy via AWS SAM/Serverless Framework
3. Create API Gateway REST API
4. Configure S3 bucket and DynamoDB table
5. Set environment variables in Lambda

### Environment Variables

```
AWS_REGION=us-east-1
DYNAMODB_TABLE_NAME=ImageMetadata
S3_BUCKET_NAME=image-storage-bucket
```

## Troubleshooting

### LocalStack not starting
```bash
docker compose down
docker volume rm montycloud_localstack-data
docker compose up -d
```

### API Gateway not found
```bash
bash scripts/quick_setup_api.sh
```

### Lambda deployment fails
```bash
python scripts/deploy_lambda.py
```

### File corruption on download
The test scripts handle base64 encoding automatically. If using curl/Postman, you may need to decode base64 responses in LocalStack environments.

## Notes

- Maximum file size: Limited by S3 (5GB per object)
- Presigned URL expiry: 1 hour (configurable)
- Supported formats: JPEG, PNG, GIF, WebP, BMP
- LocalStack behaves slightly differently from real AWS (especially base64 handling)

## License

MIT License - See LICENSE file for details

## Support

For issues or questions, please open an issue on the project repository.
