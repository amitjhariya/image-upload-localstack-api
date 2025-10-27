# Quick Start Guide

Get the Image Service API running locally in 5 minutes.

## Prerequisites Check

Before starting, make sure you have:

```bash
# Check Docker
docker --version

# Check Python
python --version  # Should be 3.8 or higher

# Check AWS CLI
aws --version
```

## Step-by-Step Setup

### 1. Start LocalStack

```bash
docker compose up -d
```

Wait about 10 seconds for LocalStack to fully initialize.

### 2. Initialize AWS Resources

```bash
bash scripts/setup_localstack.sh
```

This creates:
- S3 bucket: `image-storage-bucket`
- DynamoDB table: `ImageMetadata`

### 3. Deploy Lambda Functions

```bash
python scripts/deploy_lambda.py
```

This deploys all 5 Lambda functions to LocalStack.

### 4. Setup API Gateway

```bash
bash scripts/quick_setup_api.sh
```

This creates the REST API with all endpoints configured.

### 5. Run Tests

```bash
python scripts/test_rest_api_presigned.py
```

This runs a complete test of the upload/download workflow using a real image file.

## Verify Everything Works

You should see output like:

```
============================================================
  🧪 API GATEWAY REST API TEST
============================================================
✅ LocalStack is running
✅ Found API: abc123xyz
...
✅ ALL TESTS PASSED!
============================================================
```

## Your API is Ready!

### Get Your API URL

```bash
export API_ID=$(aws --endpoint-url=http://localhost:4566 apigateway get-rest-apis --region us-east-1 --query 'items[0].id' --output text)
echo "http://localhost:4566/restapis/$API_ID/dev/_user_request_"
```

### Test with curl

```bash
# List images
curl "http://localhost:4566/restapis/$API_ID/dev/_user_request_/images"
```

### Test with Postman

1. Import `postman/Image-Service-API.postman_collection.json`
2. Update the `base_url` variable with your API ID
3. Start making requests!

See [Postman Guide](POSTMAN.md) for details.

## Common Issues

### "LocalStack is not running"

```bash
docker compose down
docker compose up -d
sleep 10
```

### "API Gateway not found"

```bash
bash scripts/quick_setup_api.sh
```

### "Lambda function not found"

```bash
python scripts/deploy_lambda.py
```

### Port 4566 already in use

```bash
# Find and kill the process using port 4566
# On Windows:
netstat -ano | findstr :4566

# On Mac/Linux:
lsof -ti:4566 | xargs kill -9

# Then restart LocalStack
docker compose up -d
```

## Next Steps

- Read the full [README](../README.md) for detailed documentation
- Try the [Postman collection](POSTMAN.md)
- Check out the [API examples](#) in Python and curl
- Deploy to real AWS (see deployment guide)

## One-Liner Setup

If you want to reset everything and start fresh:

```bash
docker compose down && \
docker volume rm montycloud_localstack-data 2>/dev/null; \
docker compose up -d && \
sleep 10 && \
bash scripts/setup_localstack.sh && \
python scripts/deploy_lambda.py && \
bash scripts/quick_setup_api.sh && \
python scripts/test_rest_api_presigned.py
```

## Need Help?

- Check the [troubleshooting section](#common-issues) above
- Review LocalStack logs: `docker logs montycloud-localstack-1 -f`
- Make sure all prerequisites are installed
- Open an issue if you're still stuck
