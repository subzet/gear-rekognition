"""
Storage Service Interface and Implementations.
Supports Local Filesystem and S3-compatible (Backblaze B2) storage.
"""

import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import BinaryIO, Optional, Union
import boto3
from botocore.exceptions import ClientError
from botocore.config import Config

from app.config import settings


class StorageService(ABC):
    """Abstract base class for storage services."""

    @abstractmethod
    async def upload_file(self, file_content: bytes, destination_path: str, content_type: Optional[str] = None) -> str:
        """
        Upload a file to storage.
        Returns the public URL or internal path of the uploaded file.
        """
        pass

    @abstractmethod
    async def download_file(self, source_path: str, local_destination: Union[str, Path]) -> bool:
        """Download a file from storage to local filesystem."""
        pass

    @abstractmethod
    async def delete_file(self, file_path: str) -> bool:
        """Delete a file from storage."""
        pass

    @abstractmethod
    async def delete_directory(self, directory_path: str) -> bool:
        """Delete all files in a directory."""
        pass

    @abstractmethod
    async def file_exists(self, file_path: str) -> bool:
        """Check if a file exists in storage."""
        pass

    @abstractmethod
    async def generate_presigned_url(self, file_path: str, method: str = "get", expiration: int = 3600) -> str:
        """
        Generate a presigned URL for a file.
        method: 'get' for downloading, 'put' for uploading.
        """
        pass


class LocalStorageService(StorageService):
    """Implementation of storage using the local filesystem."""

    def __init__(self, base_dir: Union[str, Path] = "data"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _get_absolute_path(self, relative_path: str) -> Path:
        return self.base_dir / relative_path

    async def upload_file(self, file_content: bytes, destination_path: str, content_type: Optional[str] = None) -> str:
        full_path = self._get_absolute_path(destination_path)
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(full_path, "wb") as f:
            f.write(file_content)
        
        return str(full_path)

    async def download_file(self, source_path: str, local_destination: Union[str, Path]) -> bool:
        source = self._get_absolute_path(source_path)
        if not source.exists():
            return False
            
        import shutil
        shutil.copy2(source, local_destination)
        return True

    async def delete_file(self, file_path: str) -> bool:
        full_path = self._get_absolute_path(file_path)
        if full_path.exists():
            full_path.unlink()
            return True
        return False

    async def delete_directory(self, directory_path: str) -> bool:
        full_path = self._get_absolute_path(directory_path)
        if full_path.exists() and full_path.is_dir():
            import shutil
            shutil.rmtree(full_path)
            return True
        return False

    async def file_exists(self, file_path: str) -> bool:
        return self._get_absolute_path(file_path).exists()

    async def generate_presigned_url(self, file_path: str, method: str = "get", expiration: int = 3600) -> str:
        # For local storage, we just return the local file path or a specialized API URL
        # Since this is local, we'll assume the frontend can access the local API
        return f"/api/v1/storage/local/{file_path}"

    def get_full_path(self, relative_path: str) -> str:
        return str(self._get_absolute_path(relative_path))


class S3StorageService(StorageService):
    """Implementation of storage using S3-compatible service (Backblaze B2)."""

    def __init__(self):
        # B2 requires s3v4 signature version for presigned URLs
        config = Config(
            signature_version='s3v4',
            retries={'max_attempts': 3, 'mode': 'standard'}
        )
        self.s3_client = boto3.client(
            's3',
            endpoint_url=f"https://{settings.B2_ENDPOINT}",
            aws_access_key_id=settings.B2_KEY_ID,
            aws_secret_access_key=settings.B2_APPLICATION_KEY,
            config=config
        )
        self.bucket_name = settings.B2_BUCKET_NAME

    async def upload_file(self, file_content: bytes, destination_path: str, content_type: Optional[str] = None) -> str:
        extra_args = {}
        if content_type:
            extra_args['ContentType'] = content_type

        self.s3_client.put_object(
            Bucket=self.bucket_name,
            Key=destination_path,
            Body=file_content,
            **extra_args
        )
        
        # In a real S3 setup, we might return a signed URL or public URL
        # For now, we return the S3 key as the reference
        return destination_path

    async def download_file(self, source_path: str, local_destination: Union[str, Path]) -> bool:
        try:
            self.s3_client.download_file(
                self.bucket_name,
                source_path,
                str(local_destination)
            )
            return True
        except ClientError:
            return False

    async def delete_file(self, file_path: str) -> bool:
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=file_path)
            return True
        except ClientError:
            return False

    async def delete_directory(self, directory_path: str) -> bool:
        try:
            # S3 doesn't have directories, so we delete all objects with the prefix
            objects_to_delete = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=directory_path if directory_path.endswith('/') else f"{directory_path}/"
            )
            
            if 'Contents' in objects_to_delete:
                delete_keys = [{'Key': obj['Key']} for obj in objects_to_delete['Contents']]
                self.s3_client.delete_objects(
                    Bucket=self.bucket_name,
                    Delete={'Objects': delete_keys}
                )
            return True
        except ClientError:
            return False

    async def file_exists(self, file_path: str) -> bool:
        try:
            self.s3_client.head_object(Bucket=self.bucket_name, Key=file_path)
            return True
        except ClientError:
            return False

    async def generate_presigned_url(self, file_path: str, method: str = "get", expiration: int = 3600) -> str:
        """
        Generate a presigned URL for GET or PUT.
        """
        method_map = {
            "get": "get_object",
            "put": "put_object"
        }
        
        try:
            url = self.s3_client.generate_presigned_url(
                ClientMethod=method_map.get(method.lower(), "get_object"),
                Params={
                    'Bucket': self.bucket_name,
                    'Key': file_path
                },
                ExpiresIn=expiration
            )
            return url
        except ClientError as e:
            print(f"Error generating presigned URL: {e}")
            return ""

    def get_full_path(self, relative_path: str) -> str:
        # In B2, this would be the friendly URL or download URL
        return f"https://{self.bucket_name}.{settings.B2_ENDPOINT}/{relative_path}"


def get_storage_service() -> StorageService:
    """Factory function to get the appropriate storage service based on environment."""
    if settings.ENVIRONMENT in ["staging", "production"]:
        return S3StorageService()
    else:
        return LocalStorageService()

