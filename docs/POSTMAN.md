# Postman Guide

Step-by-step guide for testing the Image Service API using Postman.

## Setup

### 1. Get Your API ID

First, you need to find your API Gateway ID:

```bash
aws --endpoint-url=http://localhost:4566 apigateway get-rest-apis --region us-east-1 --query 'items[0].id' --output text
```

Save this ID - you'll need it for the base URL.

### 2. Import Collection

1. Open Postman
2. Click **Import** button
3. Select `postman/Image-Service-API.postman_collection.json`
4. Click **Import**

### 3. Configure Variables

1. Click on the collection name "Image Service API"
2. Go to the **Variables** tab
3. Update the `base_url` value:
   - Replace `YOUR_API_ID` with your actual API ID
   - Example: `http://localhost:4566/restapis/abc123xyz/dev/_user_request_`
4. Click **Save**

## Testing Workflow

### Complete Upload Flow

Follow these steps in order:

#### Step 1: Generate Presigned URL

1. Select request **"1. Generate Presigned URL"**
2. Review the request body (edit user_id, filename, tags as needed)
3. Click **Send**
4. You should get a 200 response with:
   - `image_id`
   - `upload_url`
   - `s3_key`
   - `expires_in`

The collection automatically saves `image_id` and `upload_url` for the next steps.

#### Step 2: Upload Image to S3

1. Select request **"2. Upload Image to S3"**
2. Go to the **Body** tab
3. Select **binary**
4. Click **Select File** and choose an image from your computer
5. Click **Send**
6. You should get a 200 or 204 response

> **Note**: This uploads directly to S3, not through API Gateway.

#### Step 3: Confirm Upload

1. Select request **"3. Confirm Upload"**
2. Update the `file_size` in the body to match your uploaded file size
3. Click **Send**
4. You should get a 200 response with complete metadata

#### Step 4: List Images

Select any of these requests:
- **"4. List All Images"** - Get all images
- **"5. List Images by User"** - Filter by user_id
- **"6. List Images by Tag"** - Filter by tag

#### Step 5: Download Image

1. Select request **"7. Download Image"**
2. Click **Send**
3. Click **Save Response** → **Save to a file**
4. Open the file to verify it matches your upload

#### Step 6: Delete Image

1. Select request **"8. Delete Image"**
2. Click **Send**
3. You should get a 200 response confirming deletion

## Tips

### Viewing Binary Responses

When downloading images (request #7):
- Postman may show base64-encoded data in the response body
- Use **Save Response → Save to a file** to get the actual image
- Open the saved file to verify

### Troubleshooting

**404 Errors**:
- Verify your `base_url` has the correct API ID
- Make sure LocalStack is running: `docker ps`
- Check API Gateway exists: `aws --endpoint-url=http://localhost:4566 apigateway get-rest-apis --region us-east-1`

**Upload URL Expired**:
- Presigned URLs expire after 1 hour
- Generate a new presigned URL (request #1) if yours expired

**File Size Mismatch**:
- Make sure to update the `file_size` in request #3 to match your actual file
- On Windows: `Get-Item image.jpg | Select-Object Length`
- On Mac/Linux: `ls -l image.jpg`

### Environment Variables

For managing multiple environments (local vs production), create Postman environments:

**Local Environment**:
```json
{
  "base_url": "http://localhost:4566/restapis/abc123/dev/_user_request_",
  "environment": "local"
}
```

**Production Environment**:
```json
{
  "base_url": "https://api-id.execute-api.us-east-1.amazonaws.com/prod",
  "environment": "production"
}
```

## Advanced Usage

### Testing File Upload Performance

Use Postman's collection runner:
1. Click **Runner** button
2. Select the Image Service API collection
3. Set iterations (e.g., 10 uploads)
4. Run to test multiple uploads

### Monitoring Responses

Add tests to requests for automated validation:

```javascript
// Add to Tests tab
pm.test("Status code is 200", function () {
    pm.response.to.have.status(200);
});

pm.test("Response has image_id", function () {
    const jsonData = pm.response.json();
    pm.expect(jsonData).to.have.property('image_id');
});
```

## Quick Reference

| Request | Method | Endpoint | Purpose |
|---------|--------|----------|---------|
| 1 | POST | `/images/presigned-url` | Get upload URL |
| 2 | PUT | `{upload_url}` | Upload file |
| 3 | POST | `/images/{id}/confirm` | Confirm upload |
| 4 | GET | `/images` | List all images |
| 5 | GET | `/images?user_id=X` | Filter by user |
| 6 | GET | `/images?tag=X` | Filter by tag |
| 7 | GET | `/images/{id}` | Download image |
| 8 | DELETE | `/images/{id}` | Delete image |

## Additional Resources

- [Postman Documentation](https://learning.postman.com/docs/getting-started/introduction/)
- [AWS S3 Presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/PresignedUrlUploadObject.html)
- [LocalStack Documentation](https://docs.localstack.cloud/)
