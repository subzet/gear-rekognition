"""Pydantic schemas for search."""

from typing import List, Optional

from pydantic import BaseModel, Field


# Request schemas
class SearchRequest(BaseModel):
    """Schema for search request."""

    collection_ids: List[str] = Field(..., description="List of collection IDs to search")
    item_type: Optional[str] = Field(None, description="Filter by item type (jacket/pants)")
    top_k: int = Field(10, ge=1, le=100, description="Number of results to return")
    threshold: float = Field(0.3, ge=0.0, le=1.0, description="Minimum similarity threshold")
    conf_threshold: float = Field(
        0.25, ge=0.0, le=1.0, description="Detection confidence threshold"
    )


# Response schemas
class QueryItemResponse(BaseModel):
    """Schema for query item info."""

    type: str
    confidence: float
    bbox: List[float]


class SearchResultItem(BaseModel):
    """Schema for a single search result."""

    collection_id: str
    image_id: str
    filename: str
    storage_url: str
    presigned_url: Optional[str] = None
    item_id: str
    item_type: str
    fashion_class: str
    confidence: float
    bbox: List[float]
    similarity: float
    vector_id: int


class SearchResponse(BaseModel):
    """Schema for search response."""

    query_detections: int
    query_item: Optional[QueryItemResponse]
    collections_searched: int
    total_matches: int
    results: List[SearchResultItem]
    message: Optional[str] = None
