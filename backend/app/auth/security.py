"""
منطق خالص JWT + هش پسورد. این ماژول هیچ وابستگی به FastAPI Request
یا دیتابیس ندارد؛ فقط توابع خالص (Pure functions) — تا در آینده
به‌راحتی قابل تست واحد و جایگزینی باشد.
"""

from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

from app.core.config import settings

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    return _pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return _pwd_context.verify(plain_password, hashed_password)


def _create_token(subject: str, expires_delta: timedelta, token_type: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user_id: str) -> str:
    return _create_token(user_id, settings.ACCESS_TOKEN_EXPIRE, "access")


def create_refresh_token(user_id: str) -> str:
    return _create_token(user_id, settings.REFRESH_TOKEN_EXPIRE, "refresh")


def decode_token(token: str) -> dict:
    """توکن را decode می‌کند. در صورت نامعتبر/منقضی بودن، jwt.PyJWTError می‌دهد."""
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
