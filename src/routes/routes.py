from fastapi import APIRouter

from src.modules.auth import auth_router
from src.modules.health import health_router

routes = APIRouter(prefix="/api")
routes.include_router(auth_router)
routes.include_router(health_router)
