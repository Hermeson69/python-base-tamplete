import asyncio
import bcrypt


class SecurityUtils:
    @staticmethod
    def _hash_sync(password: str) -> str:
        salt = bcrypt.gensalt(rounds=10)
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    @staticmethod
    def _compare_sync(password: str, hashed_password: str) -> bool:
        try:
            return bcrypt.checkpw(
                password.encode("utf-8"), hashed_password.encode("utf-8")
            )
        except ValueError:
            return False

    @classmethod
    async def hash_password(cls, password: str) -> str:
        return await asyncio.to_thread(cls._hash_sync, password)

    @classmethod
    async def compare_password(cls, password: str, hashed_password: str) -> bool:
        return await asyncio.to_thread(cls._compare_sync, password, hashed_password)
