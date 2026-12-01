from fastapi import APIRouter, status

from src.core import ErrorResponseSchema

from .health_controller import HealthController
from .health_schemas import HealthResponseSchema
from .health_service import HealthService

health_router = APIRouter(prefix="/health")

_health_service = HealthService()
_health_controller = HealthController(_health_service)


@health_router.get(
    "/check",
    operation_id="health_check",
    response_model=HealthResponseSchema,
    response_description="API online",
    status_code=status.HTTP_200_OK,
    tags=["Health"],
    summary="Verificar se a API está online",
    description="Retorna o status de saúde da aplicação, timestamp UTC, tempo de atividade (uptime) e ambiente atual.",
    responses={
        503: {
            "model": ErrorResponseSchema,
            "description": "Serviço indisponível",
            "content": {
                "application/json": {
                    "example": {
                        "error": {
                            "code": "HEALTH_CHECK_FAILED",
                            "message": "Serviço indisponível.",
                        }
                    }
                }
            },
        },
    },
)
async def check_health() -> dict:
    return await _health_controller.check_health()
