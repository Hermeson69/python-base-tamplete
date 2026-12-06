from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from src.api.api import app
from src.core import AppError
from src.modules.health import health_routes, health_service as health_service_module


def test_health_check_route_returns_200(monkeypatch):
    monkeypatch.setattr(
        health_service_module.redis_client,
        "ping",
        AsyncMock(return_value=True),
    )

    client = TestClient(app)
    response = client.get("/api/health/check")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["redis"] == "ok"
    assert "timestamp" in body
    assert "uptime" in body
    assert "environment" in body


def test_health_check_route_returns_503_on_app_error(monkeypatch):
    monkeypatch.setattr(
        health_routes._health_controller,
        "check_health",
        AsyncMock(side_effect=AppError("HEALTH_CHECK_FAILED")),
    )

    client = TestClient(app)
    response = client.get("/api/health/check")

    assert response.status_code == 503
    assert response.json() == {
        "error": {
            "code": "HEALTH_CHECK_FAILED",
            "message": "Serviço indisponível.",
        }
    }
