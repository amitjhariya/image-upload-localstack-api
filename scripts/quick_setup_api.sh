#!/bin/bash
# Quick API Gateway setup using AWS CLI only

ENDPOINT="http://localhost:4566"
REGION="us-east-1"
API_NAME="ImageServiceAPI"

echo "=========================================="
echo "  SETTING UP API GATEWAY"
echo "=========================================="

# Create REST API
echo -e "\n1. Creating REST API..."
API_ID=$(aws --endpoint-url=$ENDPOINT apigateway create-rest-api \
  --name "$API_NAME" \
  --description "Instagram-like Image Service API" \
  --region $REGION \
  --query 'id' --output text)

echo "✅ API Created: $API_ID"

# Get root resource
echo -e "\n2. Getting root resource..."
ROOT_ID=$(aws --endpoint-url=$ENDPOINT apigateway get-resources \
  --rest-api-id $API_ID \
  --region $REGION \
  --query 'items[?path==`/`].id' --output text)

echo "✅ Root ID: $ROOT_ID"

# Create /images resource
echo -e "\n3. Creating /images resource..."
IMAGES_ID=$(aws --endpoint-url=$ENDPOINT apigateway create-resource \
  --rest-api-id $API_ID \
  --parent-id $ROOT_ID \
  --path-part images \
  --region $REGION \
  --query 'id' --output text)

echo "✅ Images resource ID: $IMAGES_ID"

# Create /images/presigned-url resource
echo -e "\n4. Creating /images/presigned-url resource..."
PRESIGNED_ID=$(aws --endpoint-url=$ENDPOINT apigateway create-resource \
  --rest-api-id $API_ID \
  --parent-id $IMAGES_ID \
  --path-part presigned-url \
  --region $REGION \
  --query 'id' --output text)

echo "✅ Presigned-url resource ID: $PRESIGNED_ID"

# Create /images/{image_id} resource
echo -e "\n5. Creating /images/{image_id} resource..."
IMAGE_ID_RESOURCE=$(aws --endpoint-url=$ENDPOINT apigateway create-resource \
  --rest-api-id $API_ID \
  --parent-id $IMAGES_ID \
  --path-part '{image_id}' \
  --region $REGION \
  --query 'id' --output text)

echo "✅ Image ID resource ID: $IMAGE_ID_RESOURCE"

# Create /images/{image_id}/confirm resource
echo -e "\n6. Creating /images/{image_id}/confirm resource..."
CONFIRM_ID=$(aws --endpoint-url=$ENDPOINT apigateway create-resource \
  --rest-api-id $API_ID \
  --parent-id $IMAGE_ID_RESOURCE \
  --path-part confirm \
  --region $REGION \
  --query 'id' --output text)

echo "✅ Confirm resource ID: $CONFIRM_ID"

# Function to create method and integration
create_method() {
  local RESOURCE_ID=$1
  local HTTP_METHOD=$2
  local LAMBDA_NAME=$3

  echo "   Creating $HTTP_METHOD method for $LAMBDA_NAME..."

  # Create method
  aws --endpoint-url=$ENDPOINT apigateway put-method \
    --rest-api-id $API_ID \
    --resource-id $RESOURCE_ID \
    --http-method $HTTP_METHOD \
    --authorization-type NONE \
    --region $REGION > /dev/null

  # Create integration
  LAMBDA_ARN="arn:aws:lambda:$REGION:000000000000:function:$LAMBDA_NAME"
  INTEGRATION_URI="arn:aws:apigateway:$REGION:lambda:path/2015-03-31/functions/$LAMBDA_ARN/invocations"

  aws --endpoint-url=$ENDPOINT apigateway put-integration \
    --rest-api-id $API_ID \
    --resource-id $RESOURCE_ID \
    --http-method $HTTP_METHOD \
    --type AWS_PROXY \
    --integration-http-method POST \
    --uri $INTEGRATION_URI \
    --region $REGION > /dev/null

  # Create method response
  aws --endpoint-url=$ENDPOINT apigateway put-method-response \
    --rest-api-id $API_ID \
    --resource-id $RESOURCE_ID \
    --http-method $HTTP_METHOD \
    --status-code 200 \
    --region $REGION > /dev/null

  echo "   ✅ $HTTP_METHOD -> $LAMBDA_NAME configured"
}

echo -e "\n7. Configuring methods and Lambda integrations..."

# POST /images/presigned-url
create_method $PRESIGNED_ID POST generate-presigned-url

# POST /images/{image_id}/confirm
create_method $CONFIRM_ID POST confirm-upload

# POST /images
create_method $IMAGES_ID POST upload-image

# GET /images
create_method $IMAGES_ID GET list-images

# GET /images/{image_id}
create_method $IMAGE_ID_RESOURCE GET get-image

# DELETE /images/{image_id}
create_method $IMAGE_ID_RESOURCE DELETE delete-image

# Deploy API
echo -e "\n8. Deploying API to 'dev' stage..."
aws --endpoint-url=$ENDPOINT apigateway create-deployment \
  --rest-api-id $API_ID \
  --stage-name dev \
  --region $REGION > /dev/null

echo "✅ API deployed!"

# Print summary
BASE_URL="$ENDPOINT/restapis/$API_ID/dev/_user_request_"

echo -e "\n=========================================="
echo "  ✅ API GATEWAY SETUP COMPLETE!"
echo "=========================================="
echo ""
echo "API ID: $API_ID"
echo "Region: $REGION"
echo "Stage: dev"
echo ""
echo "Base URL:"
echo "  $BASE_URL"
echo ""
echo "Endpoints:"
echo "  POST   $BASE_URL/images/presigned-url"
echo "  POST   $BASE_URL/images/{image_id}/confirm"
echo "  POST   $BASE_URL/images"
echo "  GET    $BASE_URL/images"
echo "  GET    $BASE_URL/images/{image_id}"
echo "  DELETE $BASE_URL/images/{image_id}"
echo ""
echo "Test with:"
echo "  curl $BASE_URL/images"
echo ""
