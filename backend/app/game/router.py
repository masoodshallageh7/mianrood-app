"""
روت WebSocket اصلی بازی. یک کلاینت (Next.js) به این آدرس وصل می‌شود:

    wss://mianrood.alerx.ir/ws/game?token=<jwt access token>

و بعد پیام‌های JSON با این قرارداد رد و بدل می‌شوند:

کلاینت -> سرور:
    {"type": "join_queue"}
    {"type": "move", "action": "place", "point": 5}
    {"type": "move", "action": "move", "source": 5, "destination": 6}
    {"type": "move", "action": "remove", "point": 10}      # یا بدون point برای حذف از استخر
    {"type": "chat", "text": "سلام"}

سرور -> کلاینت:
    {"type": "waiting_for_opponent"}
    {"type": "matched", "room_id": "...", "your_color": "white", "opponent_name": "..."}
    {"type": "state", "room_id": "...", "board": {...}, ...}   # همان Game.snapshot()
    {"type": "mill_formed", "new_mills": [...]}
    {"type": "game_over", "result": "WHITE_WINS"}
    {"type": "opponent_disconnected"}
    {"type": "chat", "from": "white", "text": "..."}
    {"type": "error", "message": "..."}
"""

import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.auth.security import decode_token

from .manager import room_manager

router = APIRouter(tags=["game"])


@router.websocket("/ws/game")
async def game_websocket(websocket: WebSocket, token: str) -> None:
    try:
        payload = decode_token(token)
        user_id = payload["sub"]
    except (jwt.PyJWTError, KeyError):
        await websocket.close(code=4401)
        return

    await websocket.accept()

    try:
        while True:
            message = await websocket.receive_json()
            message_type = message.get("type")

            if message_type == "join_queue":
                await room_manager.join_queue(websocket, display_name=user_id)
            elif message_type == "move":
                await room_manager.handle_move(websocket, message)
            elif message_type == "chat":
                await room_manager.handle_chat(websocket, message)
            else:
                await websocket.send_json({"type": "error", "message": f"نوع پیام ناشناخته: {message_type}"})
    except WebSocketDisconnect:
        await room_manager.handle_disconnect(websocket)
