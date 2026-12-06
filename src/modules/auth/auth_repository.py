from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.infra.cache import cache_service

from ...shared import generate_id
from .auth_models import AuthModel, ProfileModel
from .auth_shemas import RegisterClientSchema

PASSWORD_RESET_PREFIX = "pwd_reset:"
PASSWORD_RESET_EMAIL_PREFIX = "pwd_reset_email:"


@dataclass
class PasswordReset:
    id: int
    public_id: str
    email: str
    code: str
    expires_at: datetime
    used_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None


class AuthRepository:
    def __init__(self) -> None:
        self._password_resets: dict[str, PasswordReset] = {}
        self._password_reset_sequence: int = 1

    async def create_user(
        self,
        session: AsyncSession,
        user_data: RegisterClientSchema,
        password_hash: str,
    ) -> AuthModel:
        new_user = AuthModel(
            email=user_data.email,
            password_hash=password_hash,
            profile=ProfileModel(
                full_name=user_data.name,
                phone=user_data.phone,
            ),
        )
        session.add(new_user)
        await session.commit()
        await session.refresh(new_user)
        return new_user

    async def get_by_email(
        self, session: AsyncSession, email: str
    ) -> Optional[AuthModel]:
        stmt = select(AuthModel).where(AuthModel.email == email).limit(1)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_public_id(
        self, session: AsyncSession, public_id: str
    ) -> Optional[AuthModel]:
        stmt = select(AuthModel).where(AuthModel.public_id == public_id).limit(1)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_user_password(
        self, session: AsyncSession, user_id: int, password_hash: str
    ) -> None:
        stmt = (
            update(AuthModel)
            .where(AuthModel.id == user_id)
            .values(
                password_hash=password_hash,
                updated_at=datetime.now(timezone.utc),
            )
        )
        await session.execute(stmt)
        await session.commit()

    async def create_password_reset(
        self, email: str, code: str, expires_at: datetime
    ) -> PasswordReset:
        ttl = max(1, int((expires_at - datetime.now(timezone.utc)).total_seconds()))

        # Invalida reset anterior do mesmo email no Redis (se existir)
        old_public_id = await cache_service.get(f"{PASSWORD_RESET_EMAIL_PREFIX}{email}")
        if old_public_id:
            await cache_service.delete(f"{PASSWORD_RESET_PREFIX}{old_public_id}")

        reset = PasswordReset(
            id=self._password_reset_sequence,
            public_id=generate_id(),
            email=email,
            code=code,
            expires_at=expires_at,
        )
        self._password_reset_sequence += 1

        stored = await cache_service.set_json(
            f"{PASSWORD_RESET_PREFIX}{reset.public_id}",
            {
                "id": reset.id,
                "public_id": reset.public_id,
                "email": reset.email,
                "code": reset.code,
                "expires_at": reset.expires_at.isoformat(),
                "used_at": None,
                "deleted_at": None,
            },
            ttl=ttl,
        )
        if stored:
            await cache_service.set(
                f"{PASSWORD_RESET_EMAIL_PREFIX}{email}", reset.public_id, ttl=ttl
            )
        else:
            # Fallback em memória caso o Redis esteja offline
            keys_to_remove = [
                k for k, r in self._password_resets.items() if r.email == email
            ]
            for k in keys_to_remove:
                del self._password_resets[k]
            self._password_resets[reset.public_id] = reset

        return reset

    async def get_password_reset(self, public_id: str) -> Optional[PasswordReset]:
        data = await cache_service.get_json(f"{PASSWORD_RESET_PREFIX}{public_id}")
        if data is not None:
            reset = PasswordReset(
                id=data["id"],
                public_id=data["public_id"],
                email=data["email"],
                code=data["code"],
                expires_at=datetime.fromisoformat(data["expires_at"]),
                used_at=(
                    datetime.fromisoformat(data["used_at"]) if data["used_at"] else None
                ),
                deleted_at=(
                    datetime.fromisoformat(data["deleted_at"])
                    if data["deleted_at"]
                    else None
                ),
            )
            if datetime.now(timezone.utc) > reset.expires_at:
                await cache_service.delete(f"{PASSWORD_RESET_PREFIX}{public_id}")
                return None
            return reset

        reset = self._password_resets.get(public_id)
        if not reset:
            return None

        if datetime.now(timezone.utc) > reset.expires_at:
            reset.deleted_at = datetime.now(timezone.utc)
            return None

        return reset

    async def mark_password_reset_as_used(self, public_id: str) -> None:
        now = datetime.now(timezone.utc)
        data = await cache_service.get_json(f"{PASSWORD_RESET_PREFIX}{public_id}")
        if data is not None:
            data["used_at"] = now.isoformat()
            data["deleted_at"] = now.isoformat()
            await cache_service.set_json(
                f"{PASSWORD_RESET_PREFIX}{public_id}", data, ttl=60
            )
            await cache_service.delete(f"{PASSWORD_RESET_EMAIL_PREFIX}{data['email']}")
            return

        reset = self._password_resets.get(public_id)
        if not reset:
            return
        reset.used_at = now
        reset.deleted_at = now
