from typing import Any, Optional

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.core import AppError, JWTService

_jwt_service = JWTService()
_bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Insira o token JWT obtido no login",
)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
) -> dict[str, Any]:
    if not credentials or credentials.scheme != "Bearer" or not credentials.credentials:
        raise AppError("UNAUTHORIZED")

    payload = _jwt_service.verify_token(credentials.credentials)
    if not payload:
        raise AppError("INVALID_TOKEN")

    return payload
