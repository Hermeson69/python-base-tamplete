from typing import Protocol, TypedDict


class UploadResult:
    key: str


class UploadParams(TypedDict):
    key: str
    body: bytes
    contentType: str


class IStorageProvider(Protocol):
    async def upload(self, params: UploadParams) -> UploadResult: ...

    async def delete(self, key: str) -> None: ...