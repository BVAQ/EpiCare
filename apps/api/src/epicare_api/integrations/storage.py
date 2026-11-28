"""Object storage boundary (MinIO locally, any S3-compatible store in production).

EEG files and parent-recorded seizure videos live in separate buckets so
retention and access policies can differ per data class.
"""

import asyncio
import io
from datetime import timedelta
from typing import Protocol, runtime_checkable

from minio import Minio

from epicare_api.core.config import Settings


@runtime_checkable
class ObjectStorage(Protocol):
    async def put(
        self, bucket: str, key: str, data: bytes, content_type: str = "application/octet-stream"
    ) -> None: ...

    async def presigned_get(self, bucket: str, key: str, ttl: timedelta) -> str: ...


class MinioStorage:
    """The official `minio` SDK is synchronous, so every call is pushed to a worker
    thread to keep the event loop free (see docs/adr/0006)."""

    def __init__(self, settings: Settings) -> None:
        self._client = Minio(
            settings.s3_endpoint,
            access_key=settings.s3_access_key.get_secret_value(),
            secret_key=settings.s3_secret_key.get_secret_value(),
            secure=settings.s3_secure,
            # Setting region skips a network round-trip to discover it on presign.
            region=settings.s3_region,
        )

    async def put(
        self, bucket: str, key: str, data: bytes, content_type: str = "application/octet-stream"
    ) -> None:
        await asyncio.to_thread(
            self._client.put_object,
            bucket,
            key,
            io.BytesIO(data),
            len(data),
            content_type=content_type,
        )

    async def presigned_get(self, bucket: str, key: str, ttl: timedelta) -> str:
        url: str = await asyncio.to_thread(
            self._client.presigned_get_object, bucket, key, expires=ttl
        )
        return url


class InMemoryStorage:
    """For unit tests and environments without MinIO."""

    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], bytes] = {}

    async def put(
        self, bucket: str, key: str, data: bytes, content_type: str = "application/octet-stream"
    ) -> None:
        self.objects[(bucket, key)] = data

    async def presigned_get(self, bucket: str, key: str, ttl: timedelta) -> str:
        if (bucket, key) not in self.objects:
            raise KeyError(f"{bucket}/{key}")
        return f"memory://{bucket}/{key}?ttl={int(ttl.total_seconds())}"


def build_object_storage(settings: Settings) -> ObjectStorage:
    match settings.storage_backend:
        case "minio":
            return MinioStorage(settings)
        case "memory":
            return InMemoryStorage()
