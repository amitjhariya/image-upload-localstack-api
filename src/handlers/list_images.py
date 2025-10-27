from typing import Dict, Any, List
from boto3.dynamodb.conditions import Attr
from src.aws_clients import AWSClients
from src.config import Config
from src.models import ImageMetadata
from src.utils import create_response, extract_query_params


def handler(event: Dict[str, Any], context: Any) -> Dict:
    """
    Lambda handler for listing images with filters

    Supported query parameters:
    - user_id: Filter by user ID
    - tag: Filter by tag (can be repeated for multiple tags)
    - limit: Maximum number of results (default: 50, max: 100)
    - last_evaluated_key: Pagination token for next page
    """
    try:
        # Extract query parameters
        params = extract_query_params(event)
        user_id = params.get('user_id')
        tag = params.get('tag')
        limit = min(int(params.get('limit', 50)), 100)
        last_evaluated_key = params.get('last_evaluated_key')

        # Get DynamoDB resource
        dynamodb = AWSClients.get_dynamodb_resource()
        table = dynamodb.Table(Config.DYNAMODB_TABLE_NAME)

        # Build scan parameters
        scan_kwargs = {
            'Limit': limit
        }

        # Add filter expressions
        filter_expressions = []

        if user_id:
            filter_expressions.append(Attr('user_id').eq(user_id))

        if tag:
            filter_expressions.append(Attr('tags').contains(tag))

        # Combine filters
        if filter_expressions:
            combined_filter = filter_expressions[0]
            for expr in filter_expressions[1:]:
                combined_filter = combined_filter & expr
            scan_kwargs['FilterExpression'] = combined_filter

        # Handle pagination
        if last_evaluated_key:
            scan_kwargs['ExclusiveStartKey'] = {'image_id': last_evaluated_key}

        # Perform scan
        response = table.scan(**scan_kwargs)

        # Convert items to ImageMetadata objects
        items = []
        for item in response.get('Items', []):
            # Convert from resource format to client format for consistency
            dynamodb_item = {
                'image_id': {'S': item['image_id']},
                'user_id': {'S': item['user_id']},
                'filename': {'S': item['filename']},
                'file_size': {'N': str(item['file_size'])},
                'content_type': {'S': item['content_type']},
                'tags': {'SS': item.get('tags', ['untagged'])},
                'description': {'S': item.get('description', '')},
                's3_key': {'S': item['s3_key']},
                'created_at': {'S': item['created_at']},
                'updated_at': {'S': item['updated_at']}
            }
            metadata = ImageMetadata.from_dynamodb_item(dynamodb_item)
            items.append(metadata.to_dict())

        # Prepare response
        result = {
            'items': items,
            'count': len(items)
        }

        # Add pagination token if more results available
        if 'LastEvaluatedKey' in response:
            result['next_token'] = response['LastEvaluatedKey']['image_id']

        return create_response(200, result)

    except ValueError as e:
        return create_response(400, {
            'error': 'Invalid query parameter',
            'message': str(e)
        })
    except Exception as e:
        return create_response(500, {
            'error': 'Internal server error',
            'message': str(e)
        })
