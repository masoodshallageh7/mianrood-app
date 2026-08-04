import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.auth.security import decode_token

from .manager import connection_manager

router = APIRouter(tags=["realtime"])


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str) -> None:
    """اتصال WebSocket با احراز هویت از طریق query param `token`
    (چون هدر Authorization در پروتکل WebSocket مرورگر قابل‌تنظیم نیست).
    """
    try:
        payload = decode_token(token)
        user_id = payload["sub"]
    except (jwt.PyJWTError, KeyError):
        await websocket.close(code=4401)
        return

    await connection_manager.connect(user_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            # نمونه: echo پیام دریافتی؛ در پروژه‌ی واقعی اینجا باید به
            # اکشن مربوطه (چت، نوتیفیکیشن، آپدیت زنده و ...) dispatch شود.
            await connection_manager.send_to_user(user_id, {"echo": data})
    except WebSocketDisconnect:
        connection_manager.disconnect(user_id, websocket)
