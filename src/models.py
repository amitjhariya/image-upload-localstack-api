from typing import Dict, Optional, List
from datetime import datetime
import uuid


class ImageMetadata:
    """Model for image metadata"""

    def __init__(
        self,
        image_id: Optional[str] = None,
        user_id: str = None,
        filename: str = None,
        file_size: int = None,
        content_type: str = None,
        tags: Optional[List[str]] = None,
        description: Optional[str] = None,
        s3_key: Optional[str] = None,
        created_at: Optional[str] = None,
        updated_at: Optional[str] = None
    ):
        self.image_id = image_id or str(uuid.uuid4())
        self.user_id = user_id
        self.filename = filename
        self.file_size = file_size
        self.content_type = content_type
        self.tags = tags or []
        self.description = description or ""
        self.s3_key = s3_key or f"images/{self.image_id}/{filename}"
        timestamp = datetime.utcnow().isoformat()
        self.created_at = created_at or timestamp
        self.updated_at = updated_at or timestamp

    def to_dynamodb_item(self) -> Dict:
        """Convert to DynamoDB item format (for resource API)"""
        item = {
            'image_id': self.image_id,
            'user_id': self.user_id,
            'filename': self.filename,
            'file_size': self.file_size,
            'content_type': self.content_type,
            'description': self.description,
            's3_key': self.s3_key,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }

        # Only add tags if they exist (DynamoDB StringSet can't be empty)
        if self.tags:
            item['tags'] = set(self.tags)  # Convert to set for StringSet

        return item

    @staticmethod
    def from_dynamodb_item(item: Dict) -> 'ImageMetadata':
        """Create ImageMetadata from DynamoDB item (handles both low-level and resource API formats)"""
        # Check if it's low-level API format (has type descriptors like 'S', 'N')
        if 'image_id' in item and isinstance(item['image_id'], dict) and 'S' in item['image_id']:
            # Low-level API format
            return ImageMetadata(
                image_id=item['image_id']['S'],
                user_id=item['user_id']['S'],
                filename=item['filename']['S'],
                file_size=int(item['file_size']['N']),
                content_type=item['content_type']['S'],
                tags=list(item.get('tags', {}).get('SS', [])),
                description=item.get('description', {}).get('S', ''),
                s3_key=item['s3_key']['S'],
                created_at=item['created_at']['S'],
                updated_at=item['updated_at']['S']
            )
        else:
            # Resource API format (Python types)
            return ImageMetadata(
                image_id=item['image_id'],
                user_id=item['user_id'],
                filename=item['filename'],
                file_size=int(item['file_size']),
                content_type=item['content_type'],
                tags=list(item.get('tags', [])),
                description=item.get('description', ''),
                s3_key=item['s3_key'],
                created_at=item['created_at'],
                updated_at=item['updated_at']
            )

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'image_id': self.image_id,
            'user_id': self.user_id,
            'filename': self.filename,
            'file_size': self.file_size,
            'content_type': self.content_type,
            'tags': self.tags,
            'description': self.description,
            's3_key': self.s3_key,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
