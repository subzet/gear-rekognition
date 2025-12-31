"""Collections API endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models.user import User
from app.features.auth.dependencies import get_current_user
from app.features.collections.schemas import (
    CollectionCreate,
    CollectionResponse,
    CollectionStatsResponse,
    CollectionUpdate,
)
from app.services.collection_service import CollectionService

router = APIRouter(prefix="/collections", tags=["Collections"])


@router.post("", response_model=CollectionResponse, status_code=status.HTTP_201_CREATED)
async def create_collection(
    collection_data: CollectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new collection."""
    service = CollectionService(db)

    collection = service.create_collection(
        name=collection_data.name,
        description=collection_data.description,
        user_id=current_user.id,
    )

    return collection


@router.get("", response_model=List[CollectionResponse])
async def list_collections(
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all collections."""
    service = CollectionService(db)
    collections = service.list_collections(
        user_id=current_user.id, limit=limit, offset=offset
    )
    return collections


@router.get("/{collection_id}", response_model=CollectionResponse)
async def get_collection(
    collection_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a collection by ID."""
    service = CollectionService(db)
    collection = service.get_collection(collection_id)

    if not collection or collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Collection not found: {collection_id}",
        )

    return collection


@router.get("/{collection_id}/stats", response_model=CollectionStatsResponse)
async def get_collection_stats(
    collection_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get collection statistics."""
    # First check ownership
    service = CollectionService(db)
    collection = service.get_collection(collection_id)
    if not collection or collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Collection not found: {collection_id}",
        )

    stats = await service.get_collection_stats(collection_id)
    return stats


@router.patch("/{collection_id}", response_model=CollectionResponse)
async def update_collection(
    collection_id: str,
    collection_data: CollectionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a collection."""
    service = CollectionService(db)
    # Check ownership
    collection = service.get_collection(collection_id)
    if not collection or collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Collection not found: {collection_id}",
        )

    collection = service.update_collection(
        collection_id,
        name=collection_data.name,
        description=collection_data.description,
    )

    return collection


@router.delete("/{collection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_collection(
    collection_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a collection."""
    service = CollectionService(db)
    # Check ownership
    collection = service.get_collection(collection_id)
    if not collection or collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Collection not found: {collection_id}",
        )

    await service.delete_collection(collection_id)
    return None
