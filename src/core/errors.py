from typing import Optional

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


class ErrorDetailSchema(BaseModel):
    code: str = Field(examples=["INVALID_CREDENTIALS"])
    message: str = Field(examples=["Email ou senha inválidos."])


class ErrorResponseSchema(BaseModel):
    error: ErrorDetailSchema


ERROR_MAP: dict[str, dict[str, object]] = {
    # Authentication Errors
    "INVALID_CREDENTIALS": {
        "status": 401,
        "message": "Email ou senha inválidos.",
    },
    "INVALID_TOKEN": {
        "status": 401,
        "message": "Token inválido ou expirado.",
    },
    "TOKEN_EXPIRED": {
        "status": 401,
        "message": "Token expirado. Faça login novamente.",
    },
    "INVALID_REFRESH_TOKEN": {
        "status": 401,
        "message": "Refresh token inválido ou expirado.",
    },
    "UNAUTHORIZED": {
        "status": 401,
        "message": "Token de autenticação não fornecido.",
    },
    "FORBIDDEN": {
        "status": 403,
        "message": "Acesso negado. Você não tem permissão para esta operação.",
    },
    "IP_BLOCKED": {
        "status": 403,
        "message": "Acesso bloqueado para este endereço IP.",
    },
    "WAF_BLOCKED": {
        "status": 403,
        "message": "Requisição bloqueada pelo WAF por conter padrão suspeito.",
    },
    "TOO_MANY_REQUESTS": {
        "status": 429,
        "message": "Muitas tentativas. Tente novamente mais tarde.",
    },
    # Email / User Errors
    "EMAIL_ALREADY_IN_USE": {
        "status": 400,
        "message": "Este email já está registrado.",
    },
    "USER_NOT_FOUND": {
        "status": 404,
        "message": "Usuário não encontrado.",
    },
    "PROFILE_NOT_FOUND": {
        "status": 404,
        "message": "Perfil não encontrado.",
    },
    # Password Reset Errors
    "EXPIRED_CODE": {
        "status": 400,
        "message": "Código de reset expirado.",
    },
    "CODE_ALREADY_USED": {
        "status": 400,
        "message": "Código de reset já utilizado.",
    },
    "INVALID_CODE": {
        "status": 400,
        "message": "Código de reset inválido.",
    },
    "PASSWORD_MISMATCH": {
        "status": 400,
        "message": "As senhas não conferem.",
    },
    # Generic Errors
    "NOT_FOUND": {
        "status": 404,
        "message": "Recurso não encontrado.",
    },
    "BAD_REQUEST": {
        "status": 400,
        "message": "Solicitação inválida.",
    },
    "INTERNAL_ERROR": {
        "status": 500,
        "message": "Erro interno do servidor. Tente novamente mais tarde.",
    },
    "HEALTH_CHECK_FAILED": {
        "status": 503,
        "message": "Serviço indisponível.",
    },
}


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: Optional[str] = None,
        status: Optional[int] = None,
    ) -> None:
        mapped = ERROR_MAP.get(code, ERROR_MAP["INTERNAL_ERROR"])
        self.code = code if code in ERROR_MAP else "INTERNAL_ERROR"
        self.status = status if status is not None else int(mapped["status"])
        self.message = message if message is not None else str(mapped["message"])
        super().__init__(self.message)


async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
            }
        },
    )
