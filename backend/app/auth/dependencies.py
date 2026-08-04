"""
Dependency هایی که سایر ماژول‌ها (users, settings, realtime, ...) برای
محافظت از روت‌های خودشان import می‌کنند. هیچ ماژول دیگری نباید مستقیم
jwt.decode را صدا بزند — همیشه از طریق همین لایه.
"""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from .security import decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user_id(token: str = Depends(oauth2_scheme)) -> str:
    """توکن Bearer را اعتبارسنجی کرده و شناسه‌ی کاربر را برمی‌گرداند.

    Raises:
        HTTPException 401: اگر توکن نامعتبر، منقضی یا از نوع اشتباه باشد.
    """
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="اعتبار احراز هویت نامعتبر است.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        raise credentials_error

    if payload.get("type") != "access":
        raise credentials_error

    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_error

    return user_id
