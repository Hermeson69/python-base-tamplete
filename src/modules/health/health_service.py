import time
from datetime import datetime, timezone

import structlog

from src.core import AppError, env
from src.infra.cache import redis_client

logger = structlog.get_logger(__name__)
_started_at = time.monotonic()


class HealthService:
    async def check_health(self) -> dict:
        try:
            try:
                redis_status = "ok" if await redis_client.ping() else "down"
            except Exception as redis_err:
                logger.warning("redis_health_check_failed", error=str(redis_err))
                redis_status = "down"

            return {
                "status": "ok",
                "redis": redis_status,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "uptime": time.monotonic() - _started_at,
                "environment": env.NODE_ENV,
            }
        except Exception as e:
            logger.error("Health check failed", error=str(e))
            raise AppError("HEALTH_CHECK_FAILED") from e
