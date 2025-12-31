"""Core ML modules for gear recognition."""

from app.core.embedder import GearEmbedder
from app.core.fashion_detector import FashionDetector
from app.core.vector_index import GearVectorIndex

__all__ = ["GearEmbedder", "FashionDetector", "GearVectorIndex"]
