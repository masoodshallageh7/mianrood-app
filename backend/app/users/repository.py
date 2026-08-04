from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import User


class UserRepository:
    """تمام پرس‌وجوهای مربوط به جدول users؛ ماژول‌های دیگر مستقیم
    به AsyncSession/User دسترسی ندارند و باید از این کلاس استفاده کنند."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_by_email(self, email: str) -> User | None:
        result = await self._db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: str) -> User | None:
        return await self._db.get(User, user_id)

    async def create(self, email: str, hashed_password: str) -> User:
        user = User(email=email, hashed_password=hashed_password)
        self._db.add(user)
        await self._db.commit()
        await self._db.refresh(user)
        return user

    async def set_fcm_token(self, user_id: str, token: str) -> None:
        user = await self.get_by_id(user_id)
        if user is not None:
            user.fcm_token = token
            await self._db.commit()
