"""Search API endpoints."""

from typing import List
import time
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models.user import User
from app.features.auth.dependencies import get_current_user
from app.features.search.schemas import SearchResponse
from app.services.search_service import SearchService
from app.services.collection_service import CollectionService
from app.core.storage import get_storage_service

router = APIRouter(prefix="/search", tags=["Search"])


@router.post("", response_model=SearchResponse)
async def search_by_image(
    collection_ids: str = Query(..., description="Comma-separated collection IDs"),
    file: UploadFile = File(..., description="Query image"),
    item_type: str = Query(None, description="Filter by item type (jacket/pants)"),
    top_k: int = Query(10, ge=1, le=100),
    threshold: float = Query(0.3, ge=0.0, le=1.0),
    conf_threshold: float = Query(0.25, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Search for similar items by uploading a query image.

    Args:
        collection_ids: Comma-separated list of collection IDs to search
        file: Query image file
        item_type: Filter by item type (jacket/pants)
        top_k: Number of results to return
        threshold: Minimum similarity threshold
        conf_threshold: Detection confidence threshold
        db: Database session
        current_user: Authenticated user

    Returns:
        Search results with similar items
    """
    # Parse collection IDs
    collection_id_list = [cid.strip() for cid in collection_ids.split(",")]

    # Check ownership for all requested collections
    coll_service = CollectionService(db)
    for cid in collection_id_list:
        collection = coll_service.get_collection(cid)
        if not collection or collection.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Collection not found or access denied: {cid}",
            )

    service = SearchService(db)

    # Save uploaded file to temporary location
    file_content = await file.read()

    with tempfile.NamedTemporaryFile(
        delete=False, suffix=Path(file.filename).suffix
    ) as temp_file:
        temp_file.write(file_content)
        temp_file_path = temp_file.name

    try:
        # Perform search
        start_time = time.time()

        # Normalize item_type for service
        normalized_item_type = item_type
        if normalized_item_type == "any":
            normalized_item_type = None

        result = await service.search_by_image(
            query_image_path=temp_file_path,
            collection_ids=collection_id_list,
            item_type=normalized_item_type,
            top_k=top_k,
            threshold=threshold,
            conf_threshold=conf_threshold,
        )

        search_time_ms = int((time.time() - start_time) * 1000)

        # Record search in database
        # Note: In a real app, you'd probably want to save the query image to a storage service first
        # For now, we use the filename as query_image_url
        query_item_info = result.get("query_item", {})
        service.create_search_record(
            user_id=current_user.id,
            collection_id=collection_id_list[0],  # Record against the first collection for now
            query_image_url=file.filename,
            item_type=item_type or "any",
            query_confidence=query_item_info.get("confidence", 0.0),
            result_count=len(result.get("results", [])),
            best_similarity=result.get("results")[0]["similarity"] if result.get("results") else None,
            search_time_ms=search_time_ms
        )

        # Populate presigned URLs for results
        storage = get_storage_service()
        for res in result.get("results", []):
            res["presigned_url"] = await storage.generate_presigned_url(res["storage_url"])

        return result

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error performing search: {str(e)}",
        )
    finally:
        # Clean up temporary file
        try:
            Path(temp_file_path).unlink()
        except Exception:
            pass
