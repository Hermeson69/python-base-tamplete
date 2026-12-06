from __future__ import annotations

from redis.asyncio import Redis

from src.core import env


class RedisClient:
    def __init__(self, redis_url: str = env.REDIS_URL) -> None:
        self.redis_url = redis_url
        self.client: Redis | None = None

    async def connect(self) -> Redis:
        if self.client is None:
            self.client = Redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
            )
        return self.client

    async def disconnect(self) -> None:
        if self.client is not None:
            await self.client.aclose()
            self.client = None

    async def ping(self) -> bool:
        client = await self.connect()
        return bool(await client.ping())


redis_client = RedisClient()
