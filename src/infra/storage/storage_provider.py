import asyncio
from dataclasses import dataclass
from typing import Protocol

import boto3
from botocore.config import Config

from src.core import env


@dataclass
class UploadResult:
    key: str


class StorageProvider(Protocol):
    async def upload(self, key: str, body: bytes, content_type: str) -> UploadResult: ...
    async def delete(self, key: str) -> None: ...


class R2StorageProvider:
    def __init__(self) -> None:
        self._client = boto3.client(
            "s3",
            region_name=env.BUCKET_REGION,
            endpoint_url=env.BUCKET_URL,
            aws_access_key_id=env.BUCKET_ACCESS_KEY,
            aws_secret_access_key=env.BUCKET_SECRET_KEY,
            config=Config(s3={"addressing_style": "path"}), 
        )

    async def upload(self, key: str, body: bytes, content_type: str) -> UploadResult:
        await asyncio.to_thread(
            self._client.put_object,
            Bucket=env.BUCKET_NAME,
            Key=key,
            Body=body,
            ContentType=content_type,
        )
        return UploadResult(key=key)

    async def delete(self, key: str) -> None:
        await asyncio.to_thread(
            self._client.delete_object,
            Bucket=env.BUCKET_NAME,
            Key=key,
        )


r2_storage_provider: StorageProvider = R2StorageProvider()