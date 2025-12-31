"""Pydantic schemas for collections."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# Request schemas
class CollectionCreate(BaseModel):
    """Schema for creating a collection."""

    name: str = Field(..., min_length=1, max_length=255, description="Collection name")
    description: Optional[str] = Field(None, description="Collection description")


class CollectionUpdate(BaseModel):
    """Schema for updating a collection."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None


# Response schemas
class CollectionResponse(BaseModel):
    """Schema for collection response."""

    id: str
    name: str
    description: Optional[str]
    status: str
    image_count: int
    item_count: int
    created_at: datetime
    index_updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CollectionStatsResponse(BaseModel):
    """Schema for collection statistics."""

    id: str
    name: str
    status: str
    image_count: int
    item_count: int
    index_exists: bool
    created_at: str
