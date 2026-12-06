from __future__ import annotations

import json
from typing import Any

from redis.exceptions import RedisError
import structlog

from .redis_client import RedisClient, redis_client

logger = structlog.get_logger(__name__)


class CacheService:
    def __init__(self, client: RedisClient = redis_client) -> None:
        self._redis = client

    async def set(self, key: str, value: str, ttl: int = 3600) -> bool:
        try:
            conn = await self._redis.connect()
            await conn.set(key, value, ex=ttl)
            return True
        except RedisError as err:
            logger.warning("redis_set_failed", key=key, error=str(err))
            return False

    async def get(self, key: str) -> str | None:
        try:
            conn = await self._redis.connect()
            return await conn.get(key)
        except RedisError as err:
            logger.warning("redis_get_failed", key=key, error=str(err))
            return None

    async def set_json(self, key: str, value: Any, ttl: int = 3600) -> bool:
        return await self.set(key, json.dumps(value), ttl=ttl)

    async def get_json(self, key: str) -> Any | None:
        raw = await self.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    async def delete(self, key: str) -> bool:
        try:
            conn = await self._redis.connect()
            await conn.delete(key)
            return True
        except RedisError as err:
            logger.warning("redis_delete_failed", key=key, error=str(err))
            return False

    async def increment(self, key: str, ttl: int = 60) -> tuple[int, int] | None:
        """Incrementa contador com TTL e retorna (contagem_atual, segundos_restantes)."""
        try:
            conn = await self._redis.connect()
            count = int(await conn.incr(key))
            if count == 1:
                await conn.expire(key, ttl)
                return count, ttl
            remaining_ttl = int(await conn.ttl(key))
            if remaining_ttl < 0:
                await conn.expire(key, ttl)
                remaining_ttl = ttl
            return count, remaining_ttl
        except RedisError as err:
            logger.warning("redis_increment_failed", key=key, error=str(err))
            return None


cache_service = CacheService()
