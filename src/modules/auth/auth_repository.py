from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ...shared import generate_id
from .auth_models import AuthModel, ProfileModel
from .auth_shemas import RegisterClientSchema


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
        keys_to_remove = [
            key
            for key, reset in self._password_resets.items()
            if reset.email == email
        ]
        for key in keys_to_remove:
            del self._password_resets[key]

        reset = PasswordReset(
            id=self._password_reset_sequence,
            public_id=generate_id(),
            email=email,
            code=code,
            expires_at=expires_at,
        )
        self._password_reset_sequence += 1
        self._password_resets[reset.public_id] = reset
        return reset

    async def get_password_reset(self, public_id: str) -> Optional[PasswordReset]:
        reset = self._password_resets.get(public_id)
        if not reset:
            return None

        if datetime.now(timezone.utc) > reset.expires_at:
            reset.deleted_at = datetime.now(timezone.utc)
            return None

        return reset

    async def mark_password_reset_as_used(self, public_id: str) -> None:
        reset = self._password_resets.get(public_id)
        if not reset:
            return

        now = datetime.now(timezone.utc)
        reset.used_at = now
        reset.deleted_at = now
