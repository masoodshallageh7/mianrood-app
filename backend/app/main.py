"""
نقطه‌ی ورود اصلی برنامه. این فایل فقط ماژول‌ها را wiring می‌کند
(include_router)؛ هیچ منطق کسب‌وکاری اینجا نیست.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth.router import router as auth_router
from app.core.config import settings
from app.core.database import Base, engine
from app.game.router import router as game_router
from app.realtime.router import router as realtime_router
from app.settings.router import router as settings_router
from app.users.router import router as users_router
from app.users.models import User  # noqa: F401 — باعث ثبت شدن مدل در Base.metadata می‌شود

app = FastAPI(title="Hybrid App API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(settings_router)
app.include_router(realtime_router)
app.include_router(game_router)


@app.on_event("startup")
async def create_tables_for_dev() -> None:
    """ساخت خودکار جدول‌ها بر اساس مدل‌های ORM — فقط برای راحتی محیط dev.
    در production باید به‌جای این از Alembic migrations استفاده شود."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@app.get("/health")
async def health_check() -> dict:
    return {"status": "ok"}
