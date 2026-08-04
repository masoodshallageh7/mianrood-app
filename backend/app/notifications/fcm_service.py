"""
سرویس ارسال Push Notification از طریق Firebase Admin SDK.
باید فایل credential را از کنسول Firebase دانلود و مسیرش را در
تنظیمات (FCM_CREDENTIALS_PATH) قرار دهید.
"""

import firebase_admin
from firebase_admin import credentials, messaging

from app.core.config import settings

_app: firebase_admin.App | None = None


def _get_app() -> firebase_admin.App:
    global _app
    if _app is None:
        cred = credentials.Certificate(settings.FCM_CREDENTIALS_PATH)
        _app = firebase_admin.initialize_app(cred)
    return _app


def send_push(fcm_token: str, title: str, body: str, data: dict | None = None) -> str:
    """یک Push Notification به یک دستگاه مشخص می‌فرستد.

    Returns:
        شناسه‌ی پیام برگشتی از Firebase (برای لاگ).
    """
    _get_app()
    message = messaging.Message(
        token=fcm_token,
        notification=messaging.Notification(title=title, body=body),
        data=data or {},
    )
    return messaging.send(message)
