"""Pydantic schemas for images."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# Response schemas
class DetectedItemResponse(BaseModel):
    """Schema for detected item response."""

    id: str
    type: str
    confidence: float
    bbox: List[float]


class ImageUploadResponse(BaseModel):
    """Schema for image upload response."""

    image_id: str
    filename: str
    detections: dict  # {"jackets": int, "pants": int}
    items: Optional[List[DetectedItemResponse]] = None
    message: Optional[str] = None


class BatchUploadResponse(BaseModel):
    """Schema for batch upload response."""

    processed: int
    failed: int
    results: List[ImageUploadResponse]
    errors: List[dict]


class ImageResponse(BaseModel):
    """Schema for image response."""

    id: str
    collection_id: str
    filename: str
    storage_url: str
    presigned_url: Optional[str] = None
    item_count: int = 0
    width: Optional[int]
    height: Optional[int]
    file_size: Optional[int]
    processed_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True
