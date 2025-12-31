"""
Search Service
Handles similarity search across collections.
"""

from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models.detected_item import DetectedItem
from app.db.models.image import CollectionImage
from app.db.models.search import Search
from app.services.collection_service import CollectionService
from app.services.embeddings_service import get_embeddings_service
from app.core.storage import get_storage_service
import tempfile


class SearchService:
    """Service for similarity search."""

    def __init__(self, db: Session):
        """
        Initialize search service.

        Args:
            db: Database session
        """
        self.db = db
        self.collection_service = CollectionService(db)
        self.embeddings_service = get_embeddings_service()
        self.storage = get_storage_service()

    async def search_by_image(
        self,
        query_image_path: str,
        collection_ids: List[str],
        item_type: Optional[str] = None,  # "jacket" or "pants"
        top_k: int = 10,
        threshold: float = 0.3,
        conf_threshold: float = 0.25,
    ) -> dict:
        """
        Search for similar items by image.

        Args:
            query_image_path: Path to query image
            collection_ids: List of collection IDs to search
            item_type: Filter by item type (optional)
            top_k: Number of results to return
            threshold: Minimum similarity threshold
            conf_threshold: Detection confidence threshold

        Returns:
            Dict with search results
        """
        # Detect and extract embeddings from query image
        detections = self.embeddings_service.detect_and_extract_embeddings(
            query_image_path, conf_threshold=conf_threshold
        )

        # Combine all detected items
        all_items = []
        if item_type is None or item_type == "jacket":
            all_items.extend(detections["jackets"])
        if item_type is None or item_type == "pants":
            all_items.extend(detections["pants"])

        if not all_items:
            return {
                "query_detections": 0,
                "results": [],
                "message": "No clothing items detected in query image",
            }

        # Use the first detected item as query (or could aggregate multiple)
        query_item = all_items[0]
        query_embedding = query_item["embedding"]

        # Search across all specified collections
        all_results = []

        for collection_id in collection_ids:
            # Get collection index path in storage
            index_path = self.collection_service.get_collection_index_path(collection_id)
            index_file = f"{index_path}/faiss_index.bin"

            # Check if index exists in storage
            if not await self.storage.file_exists(index_file):
                continue

            # Load FAISS index from storage using temp dir
            try:
                with tempfile.TemporaryDirectory() as temp_dir:
                    await self.storage.download_file(f"{index_path}/faiss_index.bin", f"{temp_dir}/faiss_index.bin")
                    await self.storage.download_file(f"{index_path}/metadata.pkl", f"{temp_dir}/metadata.pkl")
                    index = self.embeddings_service.load_index(temp_dir)

                    # Search
                    search_results = self.embeddings_service.search_similar(
                        index, query_embedding, k=top_k, threshold=threshold
                    )
            except Exception as e:
                print(f"Error loading index for collection {collection_id}: {e}")
                continue

            # Enrich results with database metadata
            for result in search_results:
                vector_id = result["vector_id"]
                similarity = result["similarity"]

                # Find the detected item in database
                detected_item_result = self.db.execute(
                    select(DetectedItem)
                    .options(selectinload(DetectedItem.image))
                    .join(CollectionImage)
                    .where(
                        CollectionImage.collection_id == collection_id,
                        DetectedItem.vector_id == vector_id,
                    )
                )
                detected_item = detected_item_result.scalar_one_or_none()

                if detected_item:
                    # Get the image
                    image = detected_item.image

                    all_results.append(
                        {
                            "collection_id": collection_id,
                            "image_id": image.id,
                            "filename": image.filename,
                            "storage_url": image.storage_url,
                            "item_id": detected_item.id,
                            "item_type": detected_item.item_type.value,
                            "fashion_class": detected_item.fashion_class,
                            "confidence": detected_item.confidence,
                            "bbox": detected_item.bbox,
                            "similarity": similarity,
                            "vector_id": vector_id,
                        }
                    )

        # Sort all results by similarity
        all_results.sort(key=lambda x: x["similarity"], reverse=True)

        # Take top K
        top_results = all_results[:top_k]

        return {
            "query_detections": len(all_items),
            "query_item": {
                "type": query_item["item_type"],
                "confidence": query_item["confidence"],
                "bbox": query_item["bbox"],
            },
            "collections_searched": len(collection_ids),
            "total_matches": len(all_results),
            "results": top_results,
        }

    def create_search_record(
        self,
        user_id: str,
        collection_id: str,
        query_image_url: str,
        item_type: str,
        query_confidence: float,
        result_count: int,
        best_similarity: Optional[float],
        search_time_ms: int,
    ) -> Search:
        """
        Create a search record in the database.

        Args:
            user_id: User ID
            collection_id: Collection ID
            query_image_url: Query image URL/path
            item_type: Type of item searched
            query_confidence: Query detection confidence
            result_count: Number of results
            best_similarity: Best similarity score
            search_time_ms: Search duration in milliseconds

        Returns:
            Created Search instance
        """
        search = Search(
            user_id=user_id,
            collection_id=collection_id,
            query_image_url=query_image_url,
            item_type=item_type,
            query_confidence=query_confidence,
            result_count=result_count,
            best_similarity=best_similarity,
            search_time_ms=search_time_ms,
        )

        self.db.add(search)
        self.db.commit()
        self.db.refresh(search)

        return search

    def get_search_history(
        self,
        user_id: Optional[str] = None,
        collection_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Search]:
        """
        Get search history.

        Args:
            user_id: Filter by user ID (optional)
            collection_id: Filter by collection ID (optional)
            limit: Maximum number of results
            offset: Offset for pagination

        Returns:
            List of Search instances
        """
        query = select(Search).limit(limit).offset(offset)

        if user_id:
            query = query.where(Search.user_id == user_id)
        if collection_id:
            query = query.where(Search.collection_id == collection_id)

        result = self.db.execute(query)
        return list(result.scalars().all())
