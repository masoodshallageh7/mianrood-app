"""
تنظیمات مرکزی پروژه — تنها منبع حقیقت برای مقادیر پیکربندی.
تمام ماژول‌ها باید این فایل را import کنند، نه این‌که مقادیر را
مستقیم از os.environ بخوانند.
"""

import os
from datetime import timedelta

from dotenv import load_dotenv

# فایل .env را (اگر وجود داشته باشد) به os.environ لود می‌کند؛ اگر
# متغیری از قبل در محیط ست شده باشد (مثلاً در تنظیمات سرویس ویندوز)
# override نمی‌شود.
load_dotenv()


class Settings:
    # --- Auth / JWT ---
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "CHANGE_ME_IN_PRODUCTION")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE: timedelta = timedelta(minutes=15)
    REFRESH_TOKEN_EXPIRE: timedelta = timedelta(days=30)

    # --- Database ---
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", "postgresql+asyncpg://user:pass@localhost:5432/app_db"
    )

    # --- Firebase Cloud Messaging ---
    FCM_CREDENTIALS_PATH: str = os.getenv(
        "FCM_CREDENTIALS_PATH", "./firebase-credentials.json"
    )

    # --- CORS ---
    ALLOWED_ORIGINS: list[str] = os.getenv(
        "ALLOWED_ORIGINS", "http://localhost:3000"
    ).split(",")


settings = Settings()
