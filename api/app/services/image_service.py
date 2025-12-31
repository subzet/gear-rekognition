"""
Image Service
Handles image upload, processing, and embedding extraction.
"""

import hashlib
from datetime import datetime, UTC
from pathlib import Path
from typing import List, Optional

from PIL import Image as PILImage
from sqlalchemy.orm import Session

from app.db.models.collection import Collection, CollectionStatus
from app.db.models.detected_item import DetectedItem, ItemType
from app.db.models.image import CollectionImage
from app.services.collection_service import CollectionService
from app.services.embeddings_service import get_embeddings_service
from app.core.storage import get_storage_service
import tempfile


class ImageService:
    """Service for managing images and processing."""

    def __init__(self, db: Session):
        """
        Initialize image service.

        Args:
            db: Database session
        """
        self.db = db
        self.collection_service = CollectionService(db)
        self.embeddings_service = get_embeddings_service()
        self.storage = get_storage_service()

    async def upload_and_process_image(
        self,
        collection_id: str,
        file_content: bytes,
        filename: str,
        conf_threshold: float = 0.25,
        storage_url: Optional[str] = None, # If already uploaded
    ) -> dict:
        """
        Upload an image, process it, and update the collection index.

        Args:
            collection_id: Collection UUID
            file_content: Image file bytes
            filename: Original filename
            conf_threshold: Detection confidence threshold
            storage_url: Pre-existing storage URL/path (optional)

        Returns:
            Dict with processing results
        """
        # Get collection
        collection = self.collection_service.get_collection(collection_id)
        if not collection:
            raise ValueError(f"Collection not found: {collection_id}")

        # Save image to storage if not already there
        if not storage_url:
            uploads_path = self.collection_service.get_collection_uploads_path(collection_id)
            storage_path = f"{uploads_path}/{filename}"
            
            # Upload to storage
            storage_url = await self.storage.upload_file(file_content, storage_path)

        # We need a local path for processing (YOLO/CLIP)
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(filename).suffix) as temp_file:
            temp_file.write(file_content)
            local_path = temp_file.name

        # Get image dimensions
        try:
            pil_image = PILImage.open(local_path)
            width, height = pil_image.size
            file_size = len(file_content)
        except Exception as e:
            width, height, file_size = None, None, len(file_content)

        # Create CollectionImage record
        collection_image = CollectionImage(
            collection_id=collection_id,
            filename=filename,
            storage_url=storage_url,
            width=width,
            height=height,
            file_size=file_size,
        )

        self.db.add(collection_image)
        self.db.flush()  # Get the ID without committing

        # Process image (detect clothing and extract embeddings)
        try:
            detections = self.embeddings_service.detect_and_extract_embeddings(
                local_path, conf_threshold=conf_threshold
            )

            # Combine all items (jackets + pants)
            all_items = detections["jackets"] + detections["pants"]

            if not all_items:
                # No detections found
                collection_image.processed_at = datetime.now(UTC)
                self.db.commit()
                self.db.refresh(collection_image)

                return {
                    "image_id": collection_image.id,
                    "filename": filename,
                    "detections": {"jackets": 0, "pants": 0},
                    "message": "No clothing items detected",
                }

            # Load or create FAISS index
            index_path = self.collection_service.get_collection_index_path(collection_id)
            index_file = f"{index_path}/faiss_index.bin"
            index_exists = await self.storage.file_exists(index_file)

            # Create a temp directory for FAISS processing
            with tempfile.TemporaryDirectory() as temp_dir:
                if index_exists:
                    # Download index files to temp dir
                    await self.storage.download_file(f"{index_path}/faiss_index.bin", f"{temp_dir}/faiss_index.bin")
                    await self.storage.download_file(f"{index_path}/metadata.pkl", f"{temp_dir}/metadata.pkl")
                    index = self.embeddings_service.load_index(temp_dir)
                else:
                    index = None

                # Add items to index and create database records
                detected_items_db = []

                for item in all_items:
                    # Extract embedding for indexing
                    embedding = item["embedding"]
                    embedding_hash = hashlib.sha256(embedding.tobytes()).hexdigest()

                    # Add to index
                    if index is None:
                        # Create new index with first item
                        index = self.embeddings_service.create_index_from_items([item])
                        vector_id = 0
                    else:
                        # Add to existing index
                        vector_ids = self.embeddings_service.add_items_to_index(
                            index, [item]
                        )
                        vector_id = vector_ids[0]

                    # Create DetectedItem record
                    detected_item = DetectedItem(
                        collection_image_id=collection_image.id,
                        item_type=ItemType(item["item_type"]),
                        fashion_class=item["fashion_class"],
                        confidence=item["confidence"],
                        bbox=item["bbox"],
                        vector_id=vector_id,
                        embedding_hash=embedding_hash,
                    )

                    self.db.add(detected_item)
                    detected_items_db.append(detected_item)

                # Save updated index to temp dir then upload
                self.embeddings_service.save_index(index, temp_dir)
                
                # Upload files from temp_dir
                for filename_to_upload in ["faiss_index.bin", "metadata.pkl"]:
                    with open(f"{temp_dir}/{filename_to_upload}", "rb") as f:
                        content = f.read()
                        await self.storage.upload_file(content, f"{index_path}/{filename_to_upload}")

            # Mark image as processed
            collection_image.processed_at = datetime.now(UTC)

            # Update collection counts and status
            self.collection_service.increment_counts(
                collection_id, images=1, items=len(all_items)
            )

            self.collection_service.update_collection(
                collection_id, status=CollectionStatus.READY
            )

            self.db.commit()
            self.db.refresh(collection_image)

            return {
                "image_id": collection_image.id,
                "filename": filename,
                "detections": {
                    "jackets": len(detections["jackets"]),
                    "pants": len(detections["pants"]),
                },
                "items": [
                    {
                        "id": item.id,
                        "type": item.item_type.value,
                        "confidence": item.confidence,
                        "bbox": item.bbox,
                    }
                    for item in detected_items_db
                ],
            }

        except Exception as e:
            self.db.rollback()
            # Delete from storage on error
            await self.storage.delete_file(storage_path)
            raise Exception(f"Error processing image: {str(e)}")
        finally:
            # Clean up local temp file
            if 'local_path' in locals() and Path(local_path).exists():
                Path(local_path).unlink()

    async def upload_and_process_batch(
        self,
        collection_id: str,
        files: List[tuple[bytes, str]],  # List of (content, filename) tuples
        conf_threshold: float = 0.25,
    ) -> dict:
        """
        Upload and process multiple images.

        Args:
            collection_id: Collection UUID
            files: List of (file_content, filename) tuples
            conf_threshold: Detection confidence threshold

        Returns:
            Dict with batch processing results
        """
        results = []
        errors = []

        for file_content, filename in files:
            try:
                result = await self.upload_and_process_image(
                    collection_id, file_content, filename, conf_threshold
                )
                results.append(result)
            except Exception as e:
                errors.append({"filename": filename, "error": str(e)})

        return {
            "processed": len(results),
            "failed": len(errors),
            "results": results,
            "errors": errors,
        }

    def get_collection_images(
        self, collection_id: str, limit: int = 100, offset: int = 0
    ) -> List[CollectionImage]:
        """
        Get images for a collection.

        Args:
            collection_id: Collection UUID
            limit: Maximum number of results
            offset: Offset for pagination

        Returns:
            List of CollectionImage instances
        """
        from sqlalchemy import select

        result = self.db.execute(
            select(CollectionImage)
            .where(CollectionImage.collection_id == collection_id)
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    def get_image(self, image_id: str) -> Optional[CollectionImage]:
        """
        Get an image by ID.

        Args:
            image_id: Image UUID

        Returns:
            CollectionImage instance or None
        """
        from sqlalchemy import select

        result = self.db.execute(
            select(CollectionImage).where(CollectionImage.id == image_id)
        )
        return result.scalar_one_or_none()
