from __future__ import annotations

from datetime import timedelta
from typing import Literal, Optional

from fastapi import Response

from src.core import env
from .jwt_service import parse_expiration

ACCESS_TOKEN_COOKIE = "access_token"
REFRESH_TOKEN_COOKIE = "refresh_token"


def set_token(
    response: Response,
    access_token: str,
    refresh_token: Optional[str] = None,
    *,
    samesite: Literal["lax", "strict", "none"] = "lax",
) -> None:
    """Define os cookies HttpOnly de access_token (e refresh_token, se informado)."""
    secure = not env.is_dev
    access_max_age = int(
        parse_expiration(env.JWT_EXPIRATION, default=timedelta(minutes=15)).total_seconds()
    )

    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE,
        value=access_token,
        httponly=True,
        secure=secure,
        samesite=samesite,
        max_age=access_max_age,
        path="/",
    )

    if refresh_token:
        refresh_max_age = int(
            parse_expiration(
                env.JWT_SECRET_REFRESH_EXPIRATION, default=timedelta(days=30)
            ).total_seconds()
        )
        response.set_cookie(
            key=REFRESH_TOKEN_COOKIE,
            value=refresh_token,
            httponly=True,
            secure=secure,
            samesite=samesite,
            max_age=refresh_max_age,
            path="/",
        )


def clear_token(
    response: Response,
    *,
    samesite: Literal["lax", "strict", "none"] = "lax",
) -> None:
    """Remove os cookies de autenticação no logout."""
    secure = not env.is_dev
    response.delete_cookie(
        key=ACCESS_TOKEN_COOKIE,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path="/",
    )
    response.delete_cookie(
        key=REFRESH_TOKEN_COOKIE,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path="/",
    )
