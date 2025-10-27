#!/bin/bash
# Run Swagger UI for API testing

ENDPOINT="http://localhost:4566"
REGION="us-east-1"

echo "=========================================="
echo "  SWAGGER UI FOR IMAGE SERVICE API"
echo "=========================================="

# Get API ID
API_ID=$(aws --endpoint-url=$ENDPOINT apigateway get-rest-apis --region $REGION \
  --query 'items[0].id' --output text)

if [ -z "$API_ID" ] || [ "$API_ID" == "None" ]; then
  echo "❌ No API Gateway found!"
  echo ""
  echo "Please run setup first:"
  echo "  bash scripts/setup_localstack.sh"
  echo "  python scripts/deploy_lambda.py"
  echo "  bash scripts/quick_setup_api.sh"
  exit 1
fi

echo "✅ API Gateway ID: $API_ID"
echo ""

# Update swagger.yaml with actual API ID
if [ -f swagger.yaml ]; then
  sed -i.bak "s/YOUR_API_ID_HERE/$API_ID/g" swagger.yaml
  echo "✅ Updated swagger.yaml with API ID"
else
  echo "❌ swagger.yaml not found!"
  exit 1
fi

echo ""
echo "Starting Swagger UI..."
echo ""
echo "Swagger UI will be available at:"
echo "  http://localhost:8080"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Run Swagger UI in Docker
docker run -p 8080:8080 \
  -e SWAGGER_JSON=/swagger/swagger.yaml \
  -v "$(pwd)/swagger.yaml:/swagger/swagger.yaml" \
  swaggerapi/swagger-ui

# Restore backup
mv swagger.yaml.bak swagger.yaml 2>/dev/null
