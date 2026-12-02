from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import ErrorResponseSchema
from src.db import get_async_session
from src.shared import JWTService, clear_token, set_token

from .auth_controller import AuthController
from .auth_repository import AuthRepository
from .auth_service import AuthService
from .auth_shemas import (
    CheckPasswordResetResponseSchema,
    CheckPasswordResetSchema,
    LoginClientSchema,
    LoginResponseSchema,
    LogoutResponseSchema,
    LogoutSchema,
    RefreshTokenResponseSchema,
    RefreshTokenSchema,
    RegisterClientSchema,
    RegisterResponseSchema,
    ResetPasswordResponseSchema,
    ResetPasswordSchema,
    SendPasswordResetResponseSchema,
    SendPasswordResetSchema,
)

auth_router = APIRouter(prefix="/auth")

_auth_repository = AuthRepository()
_jwt_service = JWTService()
_auth_service = AuthService(_auth_repository, _jwt_service)
_auth_controller = AuthController(_auth_service)


def _error_example(code: str, message: str) -> dict:
    return {
        "application/json": {
            "example": {"error": {"code": code, "message": message}}
        }
    }


@auth_router.post(
    "/register",
    operation_id="auth_register",
    response_model=RegisterResponseSchema,
    response_description="Cliente registrado com sucesso",
    status_code=status.HTTP_201_CREATED,
    tags=["Auth"],
    summary="Registrar novo cliente",
    description="Cria um novo usuário e seu respectivo perfil no banco de dados.",
    responses={
        400: {
            "model": ErrorResponseSchema,
            "description": "Email já registrado ou dados inválidos",
            "content": _error_example(
                "EMAIL_ALREADY_IN_USE", "Este email já está registrado."
            ),
        },
    },
)
async def register(
    data: RegisterClientSchema,
    session: AsyncSession = Depends(get_async_session),
) -> RegisterResponseSchema:
    return await _auth_controller.create_client(session, data)


@auth_router.post(
    "/login",
    operation_id="auth_login",
    response_model=LoginResponseSchema,
    response_description="Login realizado com sucesso",
    status_code=status.HTTP_200_OK,
    tags=["Auth"],
    summary="Login do cliente",
    description="Autentica o cliente com email e senha e retorna o par de tokens JWT (access e refresh).",
    responses={
        401: {
            "model": ErrorResponseSchema,
            "description": "Email ou senha inválidos",
            "content": _error_example(
                "INVALID_CREDENTIALS", "Email ou senha inválidos."
            ),
        },
    },
)
async def login(
    data: LoginClientSchema,
    response: Response,
    session: AsyncSession = Depends(get_async_session),
) -> LoginResponseSchema:
    result = await _auth_controller.login(session, data)
    set_token(response, result.access_token, result.refresh_token)
    return result


@auth_router.post(
    "/jwt/refresh-token",
    operation_id="auth_refresh_token",
    response_model=RefreshTokenResponseSchema,
    response_description="Tokens renovados com sucesso",
    status_code=status.HTTP_200_OK,
    tags=["Auth"],
    summary="Renovar tokens JWT",
    description="Valida o refresh token e retorna um novo par de access e refresh token.",
    responses={
        401: {
            "model": ErrorResponseSchema,
            "description": "Refresh token inválido ou expirado",
            "content": _error_example(
                "INVALID_REFRESH_TOKEN", "Refresh token inválido ou expirado."
            ),
        },
        404: {
            "model": ErrorResponseSchema,
            "description": "Usuário não encontrado",
            "content": _error_example("USER_NOT_FOUND", "Usuário não encontrado."),
        },
    },
)
async def refresh_token(
    data: RefreshTokenSchema,
    response: Response,
    session: AsyncSession = Depends(get_async_session),
) -> RefreshTokenResponseSchema:
    result = await _auth_controller.refresh_token(session, data)
    set_token(response, result.access_token, result.refresh_token)
    return result


@auth_router.post(
    "/logout",
    operation_id="auth_logout",
    response_model=LogoutResponseSchema,
    response_description="Logout realizado com sucesso",
    status_code=status.HTTP_200_OK,
    tags=["Auth"],
    summary="Logout / revogar refresh tokens",
    description="Valida o refresh token fornecido para encerrar a sessão do usuário.",
    responses={
        401: {
            "model": ErrorResponseSchema,
            "description": "Refresh token inválido ou expirado",
            "content": _error_example(
                "INVALID_REFRESH_TOKEN", "Refresh token inválido ou expirado."
            ),
        },
        404: {
            "model": ErrorResponseSchema,
            "description": "Usuário não encontrado",
            "content": _error_example("USER_NOT_FOUND", "Usuário não encontrado."),
        },
    },
)
async def logout(
    data: LogoutSchema,
    response: Response,
    session: AsyncSession = Depends(get_async_session),
) -> LogoutResponseSchema:
    result = await _auth_controller.logout(session, data)
    clear_token(response)
    return result


@auth_router.post(
    "/forgotpassword/send",
    operation_id="auth_forgot_password_send",
    response_model=SendPasswordResetResponseSchema,
    response_description="Solicitação processada com sucesso",
    status_code=status.HTTP_200_OK,
    tags=["ForgotPassword"],
    summary="Enviar código de reset de senha",
    description="Gera e envia um código de 6 dígitos para redefinição de senha válido por 10 minutos.",
)
async def send_password_reset(
    data: SendPasswordResetSchema,
    session: AsyncSession = Depends(get_async_session),
) -> SendPasswordResetResponseSchema:
    return await _auth_controller.send_password_reset(session, data)


@auth_router.post(
    "/forgotpassword/check",
    operation_id="auth_forgot_password_check",
    response_model=CheckPasswordResetResponseSchema,
    response_description="Código validado com sucesso",
    status_code=status.HTTP_200_OK,
    tags=["ForgotPassword"],
    summary="Validar código de reset de senha",
    description="Valida o código de 6 dígitos enviado ao usuário e retorna um token temporário para alteração de senha.",
    responses={
        400: {
            "model": ErrorResponseSchema,
            "description": "Código inválido, expirado ou já utilizado",
            "content": _error_example("INVALID_CODE", "Código de reset inválido."),
        },
        404: {
            "model": ErrorResponseSchema,
            "description": "Solicitação de reset ou usuário não encontrado",
            "content": _error_example("NOT_FOUND", "Recurso não encontrado."),
        },
    },
)
async def check_password_reset(
    data: CheckPasswordResetSchema,
    session: AsyncSession = Depends(get_async_session),
) -> CheckPasswordResetResponseSchema:
    return await _auth_controller.check_password_reset(session, data)


@auth_router.post(
    "/forgotpassword/reset",
    operation_id="auth_forgot_password_reset",
    response_model=ResetPasswordResponseSchema,
    response_description="Senha alterada com sucesso",
    status_code=status.HTTP_200_OK,
    tags=["ForgotPassword"],
    summary="Resetar senha do usuário",
    description="Redefine a senha do usuário usando o token obtido em /forgotpassword/check e retorna novos tokens JWT.",
    responses={
        401: {
            "model": ErrorResponseSchema,
            "description": "Token de reset inválido ou expirado",
            "content": _error_example(
                "INVALID_TOKEN", "Token inválido ou expirado."
            ),
        },
        404: {
            "model": ErrorResponseSchema,
            "description": "Usuário não encontrado",
            "content": _error_example("USER_NOT_FOUND", "Usuário não encontrado."),
        },
    },
)
async def reset_password(
    data: ResetPasswordSchema,
    response: Response,
    session: AsyncSession = Depends(get_async_session),
) -> ResetPasswordResponseSchema:
    result = await _auth_controller.reset_password(session, data)
    set_token(response, result.access_token, result.refresh_token)
    return result
