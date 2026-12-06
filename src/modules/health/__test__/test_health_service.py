from unittest.mock import AsyncMock

import pytest

from src.core import AppError
from src.modules.health import health_service as health_service_module
from src.modules.health.health_service import HealthService


async def test_check_health_returns_ok_when_redis_is_up(monkeypatch):
    monkeypatch.setattr(
        health_service_module.redis_client,
        "ping",
        AsyncMock(return_value=True),
    )

    service = HealthService()
    result = await service.check_health()

    assert result["status"] == "ok"
    assert result["redis"] == "ok"
    assert isinstance(result["uptime"], float)
    assert result["uptime"] >= 0
    assert result["environment"] in ("development", "production", "test")
    assert "timestamp" in result


async def test_check_health_returns_redis_down_when_ping_fails(monkeypatch):
    monkeypatch.setattr(
        health_service_module.redis_client,
        "ping",
        AsyncMock(side_effect=ConnectionError("Redis offline")),
    )

    service = HealthService()
    result = await service.check_health()

    assert result["status"] == "ok"
    assert result["redis"] == "down"


async def test_check_health_raises_app_error_on_unexpected_failure(monkeypatch):
    class BrokenDatetime:
        @staticmethod
        def now(_tz=None):
            raise RuntimeError("boom")

    monkeypatch.setattr(
        health_service_module.redis_client,
        "ping",
        AsyncMock(return_value=True),
    )
    monkeypatch.setattr(health_service_module, "datetime", BrokenDatetime)

    service = HealthService()
    with pytest.raises(AppError) as exc_info:
        await service.check_health()

    assert exc_info.value.code == "HEALTH_CHECK_FAILED"
    assert exc_info.value.status == 503
