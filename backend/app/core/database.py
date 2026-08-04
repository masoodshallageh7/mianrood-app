"""
مدیریت اتصال دیتابیس (SQLAlchemy async). هر ماژول برای دسترسی به
دیتابیس فقط باید `get_db` را به‌عنوان FastAPI dependency تزریق کند.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from .config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=False, future=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


class Base(DeclarativeBase):
    """کلاس پایه‌ی مدل‌های ORM؛ هر ماژول مدل خودش را از این ارث می‌برد."""


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency استاندارد FastAPI برای گرفتن یک session دیتابیس در هر request."""
    async with AsyncSessionLocal() as session:
        yield session
