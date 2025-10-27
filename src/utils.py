import json
import base64
from decimal import Decimal
from typing import Dict, Any, Tuple


class DecimalEncoder(json.JSONEncoder):
    """JSON encoder that handles Decimal and set types from DynamoDB"""
    def default(self, obj):
        if isinstance(obj, Decimal):
            # Convert Decimal to int if it's a whole number, otherwise to float
            if obj % 1 == 0:
                return int(obj)
            return float(obj)
        if isinstance(obj, set):
            # Convert set to list for JSON serialization
            return list(obj)
        return super(DecimalEncoder, self).default(obj)


def create_response(status_code: int, body: Any, headers: Dict[str, str] = None) -> Dict:
    """Create standardized API Gateway response"""
    default_headers = {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type',
        'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS'
    }

    if headers:
        default_headers.update(headers)

    return {
        'statusCode': status_code,
        'headers': default_headers,
        'body': json.dumps(body, cls=DecimalEncoder) if not isinstance(body, str) else body
    }


def create_binary_response(status_code: int, body: bytes, content_type: str) -> Dict:
    """Create binary response for image download

    Lambda requires body to be a string, so we base64 encode it.
    Set isBase64Encoded=True so API Gateway knows to decode it.

    Note: In production AWS, this works correctly. In LocalStack, you may need
    to manually decode base64 on the client side if API Gateway doesn't decode.
    """
    import base64
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': content_type,
            'Access-Control-Allow-Origin': '*',
            'Content-Encoding': 'base64',  # Hint for client
        },
        'body': base64.b64encode(body).decode('utf-8'),
        'isBase64Encoded': True
    }


def parse_event_body(event: Dict) -> Tuple[Dict, bool]:
    """Parse event body, handling both base64 and regular JSON"""
    try:
        body = event.get('body', '{}')

        if event.get('isBase64Encoded', False):
            body = base64.b64decode(body).decode('utf-8')

        if isinstance(body, str):
            body = json.loads(body)

        return body, True
    except Exception as e:
        return {'error': str(e)}, False


def validate_image_content_type(content_type: str) -> bool:
    """Validate if content type is an allowed image format"""
    allowed_types = [
        'image/jpeg',
        'image/jpg',
        'image/png',
        'image/gif',
        'image/webp',
        'image/bmp'
    ]
    return content_type.lower() in allowed_types


def extract_query_params(event: Dict) -> Dict[str, str]:
    """Extract query parameters from API Gateway event"""
    return event.get('queryStringParameters') or {}


def extract_path_params(event: Dict) -> Dict[str, str]:
    """Extract path parameters from API Gateway event"""
    return event.get('pathParameters') or {}
