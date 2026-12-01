import time
from datetime import datetime, timezone

import structlog

from src.core import AppError, env

logger = structlog.get_logger(__name__)
_started_at = time.monotonic()


class HealthService:
    async def check_health(self) -> dict:
        try:
            return {
                "status": "ok",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "uptime": time.monotonic() - _started_at,
                "environment": env.NODE_ENV,
            }
        except Exception as e:
            logger.error("Health check failed", error=str(e))
            raise AppError("HEALTH_CHECK_FAILED") from e
