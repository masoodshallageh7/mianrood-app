from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user_id
from app.core.database import get_db

from .repository import UserRepository

router = APIRouter(prefix="/users", tags=["users"])


class MeResponse(BaseModel):
    id: str
    email: str
    display_name: str | None


class RegisterFcmTokenRequest(BaseModel):
    fcm_token: str


@router.get("/me", response_model=MeResponse)
async def get_me(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> MeResponse:
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    return MeResponse(id=user.id, email=user.email, display_name=user.display_name)


@router.post("/me/fcm-token", status_code=204)
async def register_fcm_token(
    payload: RegisterFcmTokenRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> None:
    """موبایل (Flutter) پس از دریافت توکن FCM، آن را اینجا ثبت می‌کند
    تا Push Notification از بک‌اند برای این کاربر ممکن شود."""
    repo = UserRepository(db)
    await repo.set_fcm_token(user_id, payload.fcm_token)
