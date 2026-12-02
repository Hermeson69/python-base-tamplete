from datetime import datetime, timedelta, timezone
import secrets

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import AppError, env
from src.shared import JWTService, SecurityUtils

from .auth_repository import AuthRepository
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

logger = structlog.get_logger(__name__)


class AuthService:
    def __init__(
        self, auth_repository: AuthRepository, jwt_service: JWTService
    ) -> None:
        self.auth_repository = auth_repository
        self.jwt_service = jwt_service

    async def create(
        self, session: AsyncSession, data: RegisterClientSchema
    ) -> RegisterResponseSchema:
        existing_user = await self.auth_repository.get_by_email(session, data.email)
        if existing_user:
            raise AppError("EMAIL_ALREADY_IN_USE")

        password_hash = await SecurityUtils.hash_password(data.password)
        created_user = await self.auth_repository.create_user(
            session=session,
            user_data=data,
            password_hash=password_hash,
        )

        return RegisterResponseSchema.model_validate(created_user)

    async def login(
        self, session: AsyncSession, data: LoginClientSchema
    ) -> LoginResponseSchema:
        user = await self.auth_repository.get_by_email(session, data.email)
        if not user:
            raise AppError("INVALID_CREDENTIALS")

        is_valid = await SecurityUtils.compare_password(
            data.password, user.password_hash
        )
        if not is_valid:
            raise AppError("INVALID_CREDENTIALS")

        access_token = self.jwt_service.generate_token(
            {
                "id": user.id,
                "email": user.email,
                "public_id": user.public_id,
            }
        )
        refresh_token = self.jwt_service.generate_refresh_token(user.public_id)

        return LoginResponseSchema.model_validate(
            {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "user": user,
            }
        )

    async def refresh_token(
        self, session: AsyncSession, data: RefreshTokenSchema
    ) -> RefreshTokenResponseSchema:
        decoded = self.jwt_service.verify_refresh_token(data.refresh_token)
        if not decoded or "id" not in decoded:
            raise AppError("INVALID_REFRESH_TOKEN")

        user = await self.auth_repository.get_by_public_id(session, decoded["id"])
        if not user:
            raise AppError("USER_NOT_FOUND")

        access_token = self.jwt_service.generate_token(
            {
                "id": user.id,
                "email": user.email,
                "public_id": user.public_id,
            }
        )
        refresh_token = self.jwt_service.generate_refresh_token(user.public_id)

        return RefreshTokenResponseSchema(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def logout(
        self, session: AsyncSession, data: LogoutSchema
    ) -> LogoutResponseSchema:
        decoded = self.jwt_service.verify_refresh_token(data.refresh_token)
        if not decoded or "id" not in decoded:
            raise AppError("INVALID_REFRESH_TOKEN")

        user = await self.auth_repository.get_by_public_id(session, decoded["id"])
        if not user:
            raise AppError("USER_NOT_FOUND")

        return LogoutResponseSchema(success=True)

    async def send_password_reset(
        self, session: AsyncSession, data: SendPasswordResetSchema
    ) -> SendPasswordResetResponseSchema:
        user = await self.auth_repository.get_by_email(session, data.email)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

        if not user:
            return SendPasswordResetResponseSchema(
                email=data.email,
                user_token_id=None,
                expires_at=expires_at,
            )

        code = f"{secrets.randbelow(900000) + 100000}"
        reset = await self.auth_repository.create_password_reset(
            email=data.email,
            code=code,
            expires_at=expires_at,
        )

        # TODO: integrar provedor de email quando infra/mail for adicionado
        if env.is_dev:
            logger.info("password_reset_code_generated", email=user.email, code=code)

        return SendPasswordResetResponseSchema(
            email=data.email,
            user_token_id=reset.public_id,
            expires_at=expires_at,
        )

    async def check_password_reset(
        self, session: AsyncSession, data: CheckPasswordResetSchema
    ) -> CheckPasswordResetResponseSchema:
        reset = await self.auth_repository.get_password_reset(data.user_token_id)
        if not reset:
            raise AppError("NOT_FOUND")

        if reset.expires_at < datetime.now(timezone.utc):
            raise AppError("EXPIRED_CODE")

        if reset.used_at or reset.deleted_at:
            raise AppError("CODE_ALREADY_USED")

        user = await self.auth_repository.get_by_email(session, reset.email)
        if not user:
            raise AppError("USER_NOT_FOUND")

        if data.code != reset.code:
            raise AppError("INVALID_CODE")

        await self.auth_repository.mark_password_reset_as_used(data.user_token_id)

        reset_token = self.jwt_service.generate_password_reset_token(
            user_id=user.id,
            public_user_id=user.public_id,
        )

        return CheckPasswordResetResponseSchema(reset_token=reset_token)

    async def reset_password(
        self, session: AsyncSession, data: ResetPasswordSchema
    ) -> ResetPasswordResponseSchema:
        decoded = self.jwt_service.verify_password_reset_token(data.reset_token)
        if not decoded or "public_user_id" not in decoded:
            raise AppError("INVALID_TOKEN")

        user = await self.auth_repository.get_by_public_id(
            session, decoded["public_user_id"]
        )
        if not user:
            raise AppError("USER_NOT_FOUND")

        hashed_password = await SecurityUtils.hash_password(data.new_password)
        await self.auth_repository.update_user_password(
            session=session,
            user_id=user.id,
            password_hash=hashed_password,
        )

        access_token = self.jwt_service.generate_token(
            {
                "id": user.id,
                "email": user.email,
                "public_id": user.public_id,
            }
        )
        refresh_token = self.jwt_service.generate_refresh_token(user.public_id)

        return ResetPasswordResponseSchema.model_validate(
            {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "user": user,
            }
        )
