from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import ErrorResponseSchema, JWTService
from src.db import get_async_session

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


@auth_router.post(
    "/register",
    response_model=RegisterResponseSchema,
    status_code=status.HTTP_201_CREATED,
    tags=["Auth"],
    summary="Registrar novo cliente",
    description="Cria um novo usuário e seu respectivo perfil no banco de dados.",
    responses={
        201: {"description": "Cliente registrado com sucesso"},
        400: {
            "model": ErrorResponseSchema,
            "description": "Email já registrado ou dados inválidos",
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
    response_model=LoginResponseSchema,
    status_code=status.HTTP_200_OK,
    tags=["Auth"],
    summary="Login do cliente",
    description="Autentica o cliente com email e senha e retorna o par de tokens JWT (access e refresh).",
    responses={
        200: {"description": "Login realizado com sucesso"},
        401: {
            "model": ErrorResponseSchema,
            "description": "Email ou senha inválidos",
        },
    },
)
async def login(
    data: LoginClientSchema,
    session: AsyncSession = Depends(get_async_session),
) -> LoginResponseSchema:
    return await _auth_controller.login(session, data)


@auth_router.post(
    "/jwt/refresh-token",
    response_model=RefreshTokenResponseSchema,
    status_code=status.HTTP_200_OK,
    tags=["Auth"],
    summary="Renovar tokens JWT",
    description="Valida o refresh token e retorna um novo par de access e refresh token.",
    responses={
        200: {"description": "Tokens renovados com sucesso"},
        401: {
            "model": ErrorResponseSchema,
            "description": "Refresh token inválido ou expirado",
        },
        404: {
            "model": ErrorResponseSchema,
            "description": "Usuário não encontrado",
        },
    },
)
async def refresh_token(
    data: RefreshTokenSchema,
    session: AsyncSession = Depends(get_async_session),
) -> RefreshTokenResponseSchema:
    return await _auth_controller.refresh_token(session, data)


@auth_router.post(
    "/logout",
    response_model=LogoutResponseSchema,
    status_code=status.HTTP_200_OK,
    tags=["Auth"],
    summary="Logout / revogar refresh tokens",
    description="Valida o refresh token fornecido para encerrar a sessão do usuário.",
    responses={
        200: {"description": "Logout realizado com sucesso"},
        401: {
            "model": ErrorResponseSchema,
            "description": "Refresh token inválido ou expirado",
        },
        404: {
            "model": ErrorResponseSchema,
            "description": "Usuário não encontrado",
        },
    },
)
async def logout(
    data: LogoutSchema,
    session: AsyncSession = Depends(get_async_session),
) -> LogoutResponseSchema:
    return await _auth_controller.logout(session, data)


@auth_router.post(
    "/forgotpassword/send",
    response_model=SendPasswordResetResponseSchema,
    status_code=status.HTTP_200_OK,
    tags=["ForgotPassword"],
    summary="Enviar código de reset de senha",
    description="Gera e envia um código de 6 dígitos para redefinição de senha válido por 10 minutos.",
    responses={
        200: {"description": "Solicitação processada com sucesso"},
    },
)
async def send_password_reset(
    data: SendPasswordResetSchema,
    session: AsyncSession = Depends(get_async_session),
) -> SendPasswordResetResponseSchema:
    return await _auth_controller.send_password_reset(session, data)


@auth_router.post(
    "/forgotpassword/check",
    response_model=CheckPasswordResetResponseSchema,
    status_code=status.HTTP_200_OK,
    tags=["ForgotPassword"],
    summary="Validar código de reset de senha",
    description="Valida o código de 6 dígitos enviado ao usuário e retorna um token temporário para alteração de senha.",
    responses={
        200: {"description": "Código validado com sucesso"},
        400: {
            "model": ErrorResponseSchema,
            "description": "Código inválido, expirado ou já utilizado",
        },
        404: {
            "model": ErrorResponseSchema,
            "description": "Solicitação de reset ou usuário não encontrado",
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
    response_model=ResetPasswordResponseSchema,
    status_code=status.HTTP_200_OK,
    tags=["ForgotPassword"],
    summary="Resetar senha do usuário",
    description="Redefine a senha do usuário usando o token obtido em /forgotpassword/check e retorna novos tokens JWT.",
    responses={
        200: {"description": "Senha alterada com sucesso"},
        401: {
            "model": ErrorResponseSchema,
            "description": "Token de reset inválido ou expirado",
        },
        404: {
            "model": ErrorResponseSchema,
            "description": "Usuário não encontrado",
        },
    },
)
async def reset_password(
    data: ResetPasswordSchema,
    session: AsyncSession = Depends(get_async_session),
) -> ResetPasswordResponseSchema:
    return await _auth_controller.reset_password(session, data)
