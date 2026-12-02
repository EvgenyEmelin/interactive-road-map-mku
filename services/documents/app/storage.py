import asyncio

from minio import Minio

from .config import settings

_client: Minio | None = None


def get_client() -> Minio:
    global _client
    if _client is None:
        _client = Minio(
            endpoint=settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )
    return _client


def ensure_bucket_sync() -> None:
    client = get_client()
    if not client.bucket_exists(settings.minio_bucket):
        client.make_bucket(settings.minio_bucket)


async def ensure_bucket() -> None:
    await asyncio.to_thread(ensure_bucket_sync)


async def put_object(key: str, fileobj, length: int, content_type: str) -> None:
    client = get_client()
    await asyncio.to_thread(
        client.put_object,
        settings.minio_bucket,
        key,
        fileobj,
        length,
        content_type,
    )


async def get_object(key: str):
    client = get_client()
    return await asyncio.to_thread(client.get_object, settings.minio_bucket, key)


async def remove_object(key: str) -> None:
    client = get_client()
    await asyncio.to_thread(client.remove_object, settings.minio_bucket, key)
