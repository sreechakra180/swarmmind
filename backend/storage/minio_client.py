"""MinIO client for model artifact storage."""

from __future__ import annotations

import os
from pathlib import Path

import structlog
from minio import Minio
from minio.error import S3Error

from backend.config import get_settings

logger = structlog.get_logger(__name__)


class MinIOClient:
    """Manages model artifact storage via MinIO (S3-compatible)."""

    def __init__(self) -> None:
        settings = get_settings()
        self._endpoint = settings.minio_endpoint
        self._access_key = settings.minio_access_key
        self._secret_key = settings.minio_secret_key
        self._bucket = settings.minio_bucket
        self._secure = settings.minio_secure
        self._client: Minio | None = None

    def _get_client(self) -> Minio:
        if self._client is None:
            self._client = Minio(
                self._endpoint,
                access_key=self._access_key,
                secret_key=self._secret_key,
                secure=self._secure,
            )
        return self._client

    def ensure_bucket(self) -> None:
        """Create the bucket if it doesn't exist."""
        client = self._get_client()
        if not client.bucket_exists(self._bucket):
            client.make_bucket(self._bucket)
            logger.info("created_bucket", bucket=self._bucket)
        else:
            logger.debug("bucket_exists", bucket=self._bucket)

    def upload_directory(self, local_dir: str, remote_prefix: str) -> list[str]:
        """Upload all files in a local directory to MinIO.

        Args:
            local_dir: Path to local directory
            remote_prefix: Prefix for the object key (e.g. "models/lora-v1/")

        Returns:
            List of uploaded object keys
        """
        client = self._get_client()
        uploaded: list[str] = []

        local_path = Path(local_dir)
        if not local_path.exists():
            logger.warning("upload_dir_not_found", path=local_dir)
            return uploaded

        for file_path in local_path.rglob("*"):
            if file_path.is_file():
                relative = file_path.relative_to(local_path)
                object_name = f"{remote_prefix.rstrip('/')}/{relative}"
                client.fput_object(
                    self._bucket,
                    object_name,
                    str(file_path),
                )
                uploaded.append(object_name)

        logger.info("uploaded_directory", local=local_dir, objects=len(uploaded))
        return uploaded

    def upload_file(self, local_path: str, object_name: str) -> str:
        """Upload a single file to MinIO.

        Returns:
            The object name (key) in the bucket
        """
        client = self._get_client()
        client.fput_object(self._bucket, object_name, local_path)
        logger.info("uploaded_file", path=local_path, object=object_name)
        return object_name

    def download_directory(self, remote_prefix: str, local_dir: str) -> list[str]:
        """Download all objects under a prefix to a local directory.

        Returns:
            List of downloaded file paths
        """
        client = self._get_client()
        downloaded: list[str] = []

        os.makedirs(local_dir, exist_ok=True)

        objects = client.list_objects(self._bucket, prefix=remote_prefix, recursive=True)
        for obj in objects:
            if obj.is_dir:
                continue
            relative = obj.object_name[len(remote_prefix):].lstrip("/")
            local_path = os.path.join(local_dir, relative)
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            client.fget_object(self._bucket, obj.object_name, local_path)
            downloaded.append(local_path)

        logger.info("downloaded_directory", prefix=remote_prefix, files=len(downloaded))
        return downloaded

    def download_file(self, object_name: str, local_path: str) -> str:
        """Download a single file from MinIO.

        Returns:
            The local file path
        """
        client = self._get_client()
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        client.fget_object(self._bucket, object_name, local_path)
        logger.info("downloaded_file", object=object_name, path=local_path)
        return local_path

    def delete_objects(self, prefix: str) -> int:
        """Delete all objects under a prefix.

        Returns:
            Number of objects deleted
        """
        client = self._get_client()
        objects = list(client.list_objects(self._bucket, prefix=prefix, recursive=True))
        for obj in objects:
            client.remove_object(self._bucket, obj.object_name)
        logger.info("deleted_objects", prefix=prefix, count=len(objects))
        return len(objects)

    def list_objects(self, prefix: str = "") -> list[dict]:
        """List objects in the bucket under a prefix.

        Returns:
            List of dicts with object_name, size, last_modified
        """
        client = self._get_client()
        objects = client.list_objects(self._bucket, prefix=prefix, recursive=True)
        return [
            {
                "object_name": obj.object_name,
                "size": obj.size,
                "last_modified": obj.last_modified.isoformat() if obj.last_modified else None,
            }
            for obj in objects
            if not obj.is_dir
        ]

    def health_check(self) -> bool:
        """Check if MinIO is reachable."""
        try:
            client = self._get_client()
            return client.bucket_exists(self._bucket)
        except S3Error:
            return False


# Module-level singleton
_minio: MinIOClient | None = None


def get_minio() -> MinIOClient:
    """Get the global MinIO instance."""
    global _minio
    if _minio is None:
        _minio = MinIOClient()
    return _minio
