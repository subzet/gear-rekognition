"""Images API endpoints."""

from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.orm import Session
from pathlib import Path

from app.db.session import get_db
from app.db.models.user import User
from app.features.auth.dependencies import get_current_user
from app.features.images.schemas import (
    BatchUploadResponse,
    ImageResponse,
    ImageUploadResponse,
)
from app.services.image_service import ImageService
from app.services.collection_service import CollectionService
from app.core.storage import get_storage_service
import tempfile

router = APIRouter(prefix="/collections/{collection_id}/images", tags=["Images"])


@router.get("/upload-url")
async def get_upload_url(
    collection_id: str,
    filename: str,
    content_type: str = "image/jpeg",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Generate a presigned URL for direct S3 upload.
    Note: After uploading, you must still notify the API to process the image.
    """
    # Check ownership
    coll_service = CollectionService(db)
    collection = coll_service.get_collection(collection_id)
    if not collection or collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Collection not found: {collection_id}",
        )

    storage = get_storage_service()
    uploads_path = coll_service.get_collection_uploads_path(collection_id)
    storage_path = f"{uploads_path}/{filename}"
    
    upload_url = await storage.generate_presigned_url(storage_path, method="put")
    
    return {
        "upload_url": upload_url,
        "storage_path": storage_path,
        "method": "PUT"
    }


@router.post("", response_model=ImageUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_image(
    collection_id: str,
    file: UploadFile = File(...),
    conf_threshold: float = Query(0.25, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Upload and process a single image.

    Detects clothing items and adds them to the collection index.
    """
    # Check ownership
    coll_service = CollectionService(db)
    collection = coll_service.get_collection(collection_id)
    if not collection or collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Collection not found: {collection_id}",
        )

    service = ImageService(db)

    # Read file content
    file_content = await file.read()

    try:
        result = await service.upload_and_process_image(
            collection_id=collection_id,
            file_content=file_content,
            filename=file.filename,
            conf_threshold=conf_threshold,
        )

        return result

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing image: {str(e)}",
        )


@router.post("/process-external", response_model=ImageUploadResponse, status_code=status.HTTP_201_CREATED)
async def process_external_image(
    collection_id: str,
    storage_path: str,
    filename: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Process an image that has already been uploaded to S3 via presigned URL.
    """
    # Check ownership
    coll_service = CollectionService(db)
    collection = coll_service.get_collection(collection_id)
    if not collection or collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Collection not found: {collection_id}",
        )

    service = ImageService(db)
    storage = get_storage_service()
    
    # Download from S3 to a local temp file for processing
    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(filename).suffix) as temp_file:
        if not await storage.download_file(storage_path, temp_file.name):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not find the file in storage",
            )
        
        with open(temp_file.name, "rb") as f:
            file_content = f.read()

    try:
        # Process the image
        result = await service.upload_and_process_image(
            collection_id=collection_id,
            file_content=file_content,
            filename=filename,
            storage_url=storage_path, # Pass the existing storage path
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing image: {str(e)}",
        )


@router.post("/batch", response_model=BatchUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_images_batch(
    collection_id: str,
    files: List[UploadFile] = File(...),
    conf_threshold: float = Query(0.25, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Upload and process multiple images.

    Detects clothing items in each image and adds them to the collection index.
    """
    # Check ownership
    coll_service = CollectionService(db)
    collection = coll_service.get_collection(collection_id)
    if not collection or collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Collection not found: {collection_id}",
        )

    service = ImageService(db)

    # Read all files
    files_data = []
    for file in files:
        content = await file.read()
        files_data.append((content, file.filename))

    try:
        result = await service.upload_and_process_batch(
            collection_id=collection_id,
            files=files_data,
            conf_threshold=conf_threshold,
        )

        return result

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing images: {str(e)}",
        )


@router.get("", response_model=List[ImageResponse])
async def list_images(
    collection_id: str,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List images in a collection."""
    # Check ownership
    coll_service = CollectionService(db)
    collection = coll_service.get_collection(collection_id)
    if not collection or collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Collection not found: {collection_id}",
        )

    service = ImageService(db)

    images = service.get_collection_images(
        collection_id=collection_id,
        limit=limit,
        offset=offset,
    )

    # Populate presigned URLs and item counts
    storage = get_storage_service()
    response_images = []
    for img in images:
        img_data = ImageResponse.model_validate(img)
        img_data.presigned_url = await storage.generate_presigned_url(img.storage_url)
        img_data.item_count = len(img.detected_items)
        response_images.append(img_data)

    return response_images


@router.get("/{image_id}/file")
async def get_image_file(
    collection_id: str,
    image_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Serve an image file."""
    # Check ownership
    coll_service = CollectionService(db)
    collection = coll_service.get_collection(collection_id)
    if not collection or collection.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Collection not found: {collection_id}",
        )

    service = ImageService(db)
    image = service.get_image(image_id)
    if not image or image.collection_id != collection_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Image not found: {image_id}",
        )

    storage = get_storage_service()
    
    # If using S3, redirect to a presigned URL for better performance
    if not hasattr(storage, 'base_dir'):
        presigned_url = await storage.generate_presigned_url(image.storage_url)
        if presigned_url:
            return RedirectResponse(presigned_url)
        
    # If using local storage or presigned failed, serve directly
    if hasattr(storage, 'base_dir'):
        file_path = Path(image.storage_url)
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Image file not found on disk",
            )
        return FileResponse(file_path)
    
    # Fallback for S3 if redirection isn't desired or fails
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=Path(image.filename).suffix)
    if await storage.download_file(image.storage_url, temp_file.name):
        return FileResponse(temp_file.name, background=None) # background=None means the file won't be deleted immediately by FastAPI
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Could not download image from storage",
        )
