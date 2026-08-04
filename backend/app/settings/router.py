"""
نمونه‌ی یک ماژول دامنه‌ی کسب‌وکاری مستقل. الگوی مشابه (router + schemas
+ repository) را برای هر دامنهٔ جدید تکرار کنید تا ماژول‌ها مستقل و
قابل توسعه بمانند.
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.auth.dependencies import get_current_user_id

router = APIRouter(prefix="/settings", tags=["settings"])

# در نسخه‌ی واقعی این باید در دیتابیس ذخیره شود؛ اینجا فقط ساختار نمونه است.
_FAKE_SETTINGS_STORE: dict[str, dict] = {}


class UserSettings(BaseModel):
    theme: str = "system"
    language: str = "fa"
    notifications_enabled: bool = True


@router.get("", response_model=UserSettings)
async def get_settings(user_id: str = Depends(get_current_user_id)) -> UserSettings:
    data = _FAKE_SETTINGS_STORE.get(user_id, {})
    return UserSettings(**data)


@router.put("", response_model=UserSettings)
async def update_settings(
    payload: UserSettings, user_id: str = Depends(get_current_user_id)
) -> UserSettings:
    _FAKE_SETTINGS_STORE[user_id] = payload.model_dump()
    return payload
