from typing import Any, Optional

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.core import AppError
from src.shared import ACCESS_TOKEN_COOKIE, JWTService

_jwt_service = JWTService()
_bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Insira o token JWT obtido no login",
)


def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
) -> dict[str, Any]:
    token: Optional[str] = None

    if credentials and credentials.scheme == "Bearer" and credentials.credentials:
        token = credentials.credentials
    else:
        token = request.cookies.get(ACCESS_TOKEN_COOKIE)

    if not token:
        raise AppError("UNAUTHORIZED")

    payload = _jwt_service.verify_token(token)
    if not payload:
        raise AppError("INVALID_TOKEN")

    return payload
