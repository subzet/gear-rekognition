"""
Collection Service
Handles CRUD operations for collections and index management.
"""

from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.collection import Collection, CollectionStatus
from app.core.storage import get_storage_service


class CollectionService:
    """Service for managing collections."""

    def __init__(self, db: Session):
        """
        Initialize collection service.

        Args:
            db: Database session
        """
        self.db = db
        self.storage = get_storage_service()
        self.indexes_prefix = "indexes"
        self.uploads_prefix = "uploads"

    def create_collection(
        self,
        name: str,
        description: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Collection:
        """
        Create a new collection.

        Args:
            name: Collection name
            description: Optional description
            user_id: User ID

        Returns:
            Created Collection instance
        """
        collection = Collection(
            name=name,
            description=description,
            user_id=user_id or "anonymous",
            status=CollectionStatus.CREATED,
        )

        self.db.add(collection)
        self.db.commit()
        self.db.refresh(collection)

        return collection

    def get_collection(self, collection_id: str) -> Optional[Collection]:
        """
        Get a collection by ID.

        Args:
            collection_id: Collection UUID

        Returns:
            Collection instance or None
        """
        result = self.db.execute(
            select(Collection).where(Collection.id == collection_id)
        )
        return result.scalar_one_or_none()

    def list_collections(
        self,
        user_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Collection]:
        """
        List collections.

        Args:
            user_id: Filter by user ID
            limit: Maximum number of results
            offset: Offset for pagination

        Returns:
            List of Collection instances
        """
        query = select(Collection).limit(limit).offset(offset)

        if user_id:
            query = query.where(Collection.user_id == user_id)

        result = self.db.execute(query)
        return list(result.scalars().all())

    def update_collection(
        self,
        collection_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[CollectionStatus] = None,
        image_count: Optional[int] = None,
        item_count: Optional[int] = None,
    ) -> Optional[Collection]:
        """
        Update a collection.

        Args:
            collection_id: Collection UUID
            name: New name (optional)
            description: New description (optional)
            status: New status (optional)
            image_count: New image count (optional)
            item_count: New item count (optional)

        Returns:
            Updated Collection instance or None
        """
        collection = self.get_collection(collection_id)
        if not collection:
            return None

        if name is not None:
            collection.name = name
        if description is not None:
            collection.description = description
        if status is not None:
            collection.status = status
        if image_count is not None:
            collection.image_count = image_count
        if item_count is not None:
            collection.item_count = item_count

        self.db.commit()
        self.db.refresh(collection)
        return collection

    async def delete_collection(self, collection_id: str) -> bool:
        """
        Delete a collection and all its data.

        Args:
            collection_id: Collection UUID

        Returns:
            True if deleted, False if not found
        """
        collection = self.get_collection(collection_id)
        if not collection:
            return False

        # Delete collection directory (indexes and uploads) from storage
        await self.storage.delete_directory(self.get_collection_index_path(collection_id))
        await self.storage.delete_directory(self.get_collection_uploads_path(collection_id))

        # Delete from database
        self.db.delete(collection)
        self.db.commit()

        return True

    def increment_counts(
        self, collection_id: str, images: int = 0, items: int = 0
    ) -> Optional[Collection]:
        """
        Increment image/item counts for a collection.

        Args:
            collection_id: Collection UUID
            images: Number of images to add
            items: Number of items to add

        Returns:
            Updated Collection instance or None
        """
        collection = self.get_collection(collection_id)
        if not collection:
            return None

        collection.image_count += images
        collection.item_count += items

        self.db.commit()
        self.db.refresh(collection)
        return collection

    def get_collection_index_path(self, collection_id: str) -> str:
        """
        Get the index storage path for a collection.

        Args:
            collection_id: Collection UUID

        Returns:
            Storage path to index
        """
        return f"{self.indexes_prefix}/{collection_id}"

    def get_collection_uploads_path(self, collection_id: str) -> str:
        """
        Get the uploads storage path for a collection.

        Args:
            collection_id: Collection UUID

        Returns:
            Storage path to uploads
        """
        return f"{self.uploads_prefix}/{collection_id}"

    async def get_collection_stats(self, collection_id: str) -> Optional[dict]:
        """
        Get statistics for a collection.

        Args:
            collection_id: Collection UUID

        Returns:
            Dict with collection stats or None
        """
        collection = self.get_collection(collection_id)
        if not collection:
            return None

        index_path = f"{self.get_collection_index_path(collection_id)}/faiss_index.bin"
        index_exists = await self.storage.file_exists(index_path)

        return {
            "id": collection.id,
            "name": collection.name,
            "status": collection.status.value,
            "image_count": collection.image_count,
            "item_count": collection.item_count,
            "index_exists": index_exists,
            "created_at": collection.created_at.isoformat(),
        }
