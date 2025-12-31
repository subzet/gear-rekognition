"""
Embeddings Service
Handles image processing, clothing detection, and embedding extraction.
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional

from app.config import settings
from app.core.embedder import GearEmbedder
from app.core.fashion_detector import FashionDetector
from app.core.vector_index import GearVectorIndex


class EmbeddingsService:
    """
    Service for managing embeddings and FAISS indexes.

    Singleton pattern to avoid reloading models multiple times.
    """

    _instance: Optional["EmbeddingsService"] = None
    _initialized: bool = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize the service (only once)."""
        if not self._initialized:
            print("Initializing EmbeddingsService...")

            # Initialize embedder (CLIP)
            self.embedder = GearEmbedder(
                yolo_model=settings.yolo_model_path,
                clip_model=settings.CLIP_MODEL_NAME,
            )

            # Initialize fashion detector (DeepFashion2)
            self.fashion_detector = FashionDetector(
                fashion_model_path=settings.fashion_model_path
            )

            self.__class__._initialized = True
            print("EmbeddingsService initialized successfully")

    def detect_and_extract_embeddings(
        self,
        image_path: str,
        conf_threshold: float = 0.25,
    ) -> Dict[str, List[Dict]]:
        """
        Detect clothing items and extract embeddings for each.

        Args:
            image_path: Path to image file
            conf_threshold: Confidence threshold for detections

        Returns:
            Dict with detected items and their embeddings:
            {
                'jackets': [{'bbox': [...], 'embedding': [...], 'confidence': 0.9, ...}],
                'pants': [...]
            }
        """
        # Read image
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not read image: {image_path}")

        # Detect clothing
        clothing_detections = self.fashion_detector.detect_clothing(
            image_path, conf_threshold=conf_threshold
        )

        result = {"jackets": [], "pants": []}

        # Process jackets
        for jacket in clothing_detections["jackets"]:
            bbox = jacket["bbox"]
            x1, y1, x2, y2 = map(int, bbox)

            # Extract region
            crop = image[y1:y2, x1:x2]

            # Skip very small crops
            if crop.shape[0] < 20 or crop.shape[1] < 20:
                continue

            # Resize and extract embedding
            crop_resized = cv2.resize(crop, (224, 224))
            embedding = self.embedder.extract_embedding(crop_resized)

            result["jackets"].append(
                {
                    "bbox": bbox,
                    "embedding": embedding,
                    "confidence": jacket["confidence"],
                    "fashion_class": jacket["fashion_class"],
                    "item_type": "jacket",
                }
            )

        # Process pants
        for pants in clothing_detections["pants"]:
            bbox = pants["bbox"]
            x1, y1, x2, y2 = map(int, bbox)

            # Extract region
            crop = image[y1:y2, x1:x2]

            # Skip very small crops
            if crop.shape[0] < 20 or crop.shape[1] < 20:
                continue

            # Resize and extract embedding
            crop_resized = cv2.resize(crop, (224, 224))
            embedding = self.embedder.extract_embedding(crop_resized)

            result["pants"].append(
                {
                    "bbox": bbox,
                    "embedding": embedding,
                    "confidence": pants["confidence"],
                    "fashion_class": pants["fashion_class"],
                    "item_type": "pants",
                }
            )

        return result

    def create_index_from_items(
        self, items: List[Dict], embedding_dim: int = 512
    ) -> GearVectorIndex:
        """
        Create a new FAISS index from a list of items.

        Args:
            items: List of dicts with 'embedding' and metadata
            embedding_dim: Embedding dimensionality

        Returns:
            GearVectorIndex instance
        """
        index = GearVectorIndex(embedding_dim=embedding_dim, metric="cosine")

        for item in items:
            embedding = item.pop("embedding")  # Remove embedding from metadata
            vector_id = index.add_embedding(embedding, metadata=item)
            item["vector_id"] = vector_id

        return index

    def add_items_to_index(
        self, index: GearVectorIndex, items: List[Dict]
    ) -> List[int]:
        """
        Add items to an existing FAISS index.

        Args:
            index: Existing GearVectorIndex
            items: List of dicts with 'embedding' and metadata

        Returns:
            List of assigned vector_ids
        """
        vector_ids = []

        for item in items:
            embedding = item.pop("embedding")
            vector_id = index.add_embedding(embedding, metadata=item)
            item["vector_id"] = vector_id
            vector_ids.append(vector_id)

        return vector_ids

    def search_similar(
        self,
        index: GearVectorIndex,
        query_embedding: np.ndarray,
        k: int = 10,
        threshold: Optional[float] = 0.3,
    ) -> List[Dict]:
        """
        Search for similar items in the index.

        Args:
            index: GearVectorIndex to search
            query_embedding: Query embedding vector
            k: Number of results to return
            threshold: Minimum similarity threshold

        Returns:
            List of search results with metadata
        """
        return index.search(query_embedding, k=k, threshold=threshold)

    def save_index(self, index: GearVectorIndex, save_dir: str):
        """
        Save FAISS index to disk.

        Args:
            index: GearVectorIndex to save
            save_dir: Directory path to save to
        """
        index.save(save_dir)

    def load_index(self, load_dir: str) -> GearVectorIndex:
        """
        Load FAISS index from disk.

        Args:
            load_dir: Directory path to load from

        Returns:
            GearVectorIndex instance
        """
        return GearVectorIndex.load(load_dir)

    def get_index_stats(self, index: GearVectorIndex) -> Dict:
        """
        Get statistics about an index.

        Args:
            index: GearVectorIndex

        Returns:
            Dict with stats
        """
        return index.get_stats()


# Global instance accessor
_embeddings_service_instance = None


def get_embeddings_service() -> EmbeddingsService:
    """Get or create the global EmbeddingsService instance."""
    global _embeddings_service_instance
    if _embeddings_service_instance is None:
        _embeddings_service_instance = EmbeddingsService()
    return _embeddings_service_instance
