from .health_service import HealthService


class HealthController:
    def __init__(self, health_service: HealthService) -> None:
        self.health_service = health_service

    async def check_health(self) -> dict:
        return await self.health_service.check_health()
