from datetime import datetime, timedelta, timezone
import re
from typing import Any, Optional

import jwt

from src.core import env


def parse_expiration(value: Optional[str], default: timedelta) -> timedelta:
    """Parse duration strings like '15m', '30d', '1h', '60s' into a timedelta."""
    if not value:
        return default

    cleaned = value.split("///")[0].strip().strip("'\"")
    match = re.fullmatch(r"(\d+)\s*([smhd])", cleaned, re.IGNORECASE)
    if not match:
        return default

    amount = int(match.group(1))
    unit = match.group(2).lower()
    if unit == "s":
        return timedelta(seconds=amount)
    if unit == "m":
        return timedelta(minutes=amount)
    if unit == "h":
        return timedelta(hours=amount)
    return timedelta(days=amount)


class JWTService:
    ALGORITHM = "HS256"

    def __init__(self) -> None:
        self.secret = env.JWT_SECRET
        self.access_expiration = parse_expiration(
            env.JWT_EXPIRATION, default=timedelta(minutes=15)
        )
        self.refresh_secret = env.JWT_SECRET_REFRESH or env.JWT_SECRET
        self.refresh_expiration = parse_expiration(
            env.JWT_SECRET_REFRESH_EXPIRATION, default=timedelta(days=30)
        )

    def generate_token(self, payload: dict[str, Any]) -> str:
        now = datetime.now(timezone.utc)
        to_encode = {
            **payload,
            "iat": now,
            "exp": now + self.access_expiration,
        }
        return jwt.encode(to_encode, self.secret, algorithm=self.ALGORITHM)

    def verify_token(self, token: str) -> Optional[dict[str, Any]]:
        try:
            return jwt.decode(token, self.secret, algorithms=[self.ALGORITHM])
        except jwt.PyJWTError:
            return None

    @staticmethod
    def extract_token_from_header(auth_header: Optional[str]) -> Optional[str]:
        if not auth_header:
            return None

        parts = auth_header.split(" ")
        if len(parts) != 2 or parts[0] != "Bearer":
            return None

        return parts[1]

    def generate_refresh_token(self, public_id: str) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "id": public_id,
            "iat": now,
            "exp": now + self.refresh_expiration,
        }
        return jwt.encode(payload, self.refresh_secret, algorithm=self.ALGORITHM)

    def verify_refresh_token(self, token: str) -> Optional[dict[str, Any]]:
        try:
            return jwt.decode(token, self.refresh_secret, algorithms=[self.ALGORITHM])
        except jwt.PyJWTError:
            return None

    def generate_password_reset_token(self, user_id: int, public_user_id: str) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "user_id": user_id,
            "public_user_id": public_user_id,
            "purpose": "password_reset",
            "iat": now,
            "exp": now + timedelta(minutes=10),
        }
        return jwt.encode(payload, self.secret, algorithm=self.ALGORITHM)

    def verify_password_reset_token(self, token: str) -> Optional[dict[str, Any]]:
        try:
            decoded = jwt.decode(token, self.secret, algorithms=[self.ALGORITHM])
            if decoded.get("purpose") != "password_reset":
                return None
            return decoded
        except jwt.PyJWTError:
            return None
