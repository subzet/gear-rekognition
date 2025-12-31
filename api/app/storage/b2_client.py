"""
Backblaze B2 storage client for image and index storage.
"""

from b2sdk.v2 import B2Api, InMemoryAccountInfo
from app.config import settings
import asyncio
from typing import BinaryIO, Optional
from pathlib import Path
import tarfile
import io


class B2Client:
    """
    Backblaze B2 storage client.

    Handles image uploads, downloads, and FAISS index persistence.
    """

    def __init__(self):
        """Initialize B2 API client."""
        self.info = InMemoryAccountInfo()
        self.api = B2Api(self.info)
        self.api.authorize_account(
            "production",
            settings.B2_KEY_ID,
            settings.B2_APPLICATION_KEY
        )
        self.bucket = self.api.get_bucket_by_name(settings.B2_BUCKET_NAME)

    async def upload_file(
        self,
        file_data: bytes,
        remote_path: str,
        content_type: str = "image/jpeg"
    ) -> str:
        """
        Upload file to B2 and return public URL.

        Args:
            file_data: File content as bytes
            remote_path: Path in B2 bucket (e.g., "collections/uuid/image.jpg")
            content_type: MIME type

        Returns:
            Public URL to the uploaded file
        """
        loop = asyncio.get_event_loop()

        # Run blocking B2 upload in thread pool
        file_info = await loop.run_in_executor(
            None,
            lambda: self.bucket.upload_bytes(
                file_data,
                remote_path,
                content_type=content_type
            )
        )

        # Construct public URL
        # Format: https://bucket-name.endpoint/file-path
        return f"https://{settings.B2_BUCKET_NAME}.{settings.B2_ENDPOINT}/{remote_path}"

    async def download_file(self, remote_path: str) -> bytes:
        """
        Download file from B2.

        Args:
            remote_path: Path in B2 bucket

        Returns:
            File content as bytes
        """
        loop = asyncio.get_event_loop()

        downloaded_file = await loop.run_in_executor(
            None,
            lambda: self.bucket.download_file_by_name(remote_path)
        )

        # Read file content
        buffer = io.BytesIO()
        downloaded_file.save(buffer)
        return buffer.getvalue()

    async def delete_file(self, remote_path: str) -> None:
        """
        Delete file from B2.

        Args:
            remote_path: Path in B2 bucket
        """
        loop = asyncio.get_event_loop()

        await loop.run_in_executor(
            None,
            lambda: self.bucket.delete_file_version(remote_path, None)
        )

    async def upload_faiss_index(
        self,
        collection_id: str,
        local_index_dir: Path
    ) -> str:
        """
        Upload FAISS index directory to B2 as tar.gz.

        Args:
            collection_id: UUID of the collection
            local_index_dir: Path to local FAISS index directory

        Returns:
            B2 URL to the uploaded index archive
        """
        loop = asyncio.get_event_loop()

        # Create tar.gz archive in memory
        tar_buffer = io.BytesIO()

        def create_tar():
            with tarfile.open(fileobj=tar_buffer, mode='w:gz') as tar:
                tar.add(local_index_dir, arcname='index')
            return tar_buffer.getvalue()

        tar_data = await loop.run_in_executor(None, create_tar)

        # Upload to B2
        remote_path = f"collections/{collection_id}/faiss_index.tar.gz"
        return await self.upload_file(
            tar_data,
            remote_path,
            content_type="application/gzip"
        )

    async def download_faiss_index(
        self,
        collection_id: str,
        local_dir: Path
    ) -> None:
        """
        Download and extract FAISS index from B2.

        Args:
            collection_id: UUID of the collection
            local_dir: Path to extract index to
        """
        loop = asyncio.get_event_loop()

        # Download archive
        remote_path = f"collections/{collection_id}/faiss_index.tar.gz"
        tar_data = await self.download_file(remote_path)

        # Extract tar.gz
        def extract_tar():
            tar_buffer = io.BytesIO(tar_data)
            with tarfile.open(fileobj=tar_buffer, mode='r:gz') as tar:
                tar.extractall(local_dir)

        await loop.run_in_executor(None, extract_tar)

    async def file_exists(self, remote_path: str) -> bool:
        """
        Check if file exists in B2.

        Args:
            remote_path: Path in B2 bucket

        Returns:
            True if file exists, False otherwise
        """
        loop = asyncio.get_event_loop()

        try:
            await loop.run_in_executor(
                None,
                lambda: self.bucket.get_file_info_by_name(remote_path)
            )
            return True
        except Exception:
            return False


# Singleton instance
_b2_client: Optional[B2Client] = None


def get_b2_client() -> B2Client:
    """Get or create B2 client singleton."""
    global _b2_client
    if _b2_client is None:
        _b2_client = B2Client()
    return _b2_client
