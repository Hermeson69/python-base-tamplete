from sqlalchemy.ext.asyncio import AsyncSession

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


class AuthController:
    def __init__(self, auth_service: AuthService) -> None:
        self.auth_service = auth_service

    async def create_client(
        self, session: AsyncSession, data: RegisterClientSchema
    ) -> RegisterResponseSchema:
        return await self.auth_service.create(session, data)

    async def login(
        self, session: AsyncSession, data: LoginClientSchema
    ) -> LoginResponseSchema:
        return await self.auth_service.login(session, data)

    async def refresh_token(
        self, session: AsyncSession, data: RefreshTokenSchema
    ) -> RefreshTokenResponseSchema:
        return await self.auth_service.refresh_token(session, data)

    async def logout(
        self, session: AsyncSession, data: LogoutSchema
    ) -> LogoutResponseSchema:
        return await self.auth_service.logout(session, data)

    async def send_password_reset(
        self, session: AsyncSession, data: SendPasswordResetSchema
    ) -> SendPasswordResetResponseSchema:
        return await self.auth_service.send_password_reset(session, data)

    async def check_password_reset(
        self, session: AsyncSession, data: CheckPasswordResetSchema
    ) -> CheckPasswordResetResponseSchema:
        return await self.auth_service.check_password_reset(session, data)

    async def reset_password(
        self, session: AsyncSession, data: ResetPasswordSchema
    ) -> ResetPasswordResponseSchema:
        return await self.auth_service.reset_password(session, data)
