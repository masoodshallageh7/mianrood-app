"""
مدیریت اتصالات WebSocket فعال. برای مقیاس تک-پروسه کافی است؛ برای
مقیاس چند-اینستنسی (چند پروسه/سرور) باید این را با یک Pub/Sub
(مثلاً Redis) جایگزین کنید تا پیام بین اینستنس‌ها هم رِلی شود.
"""

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[str, list[WebSocket]] = {}

    async def connect(self, user_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.setdefault(user_id, []).append(websocket)

    def disconnect(self, user_id: str, websocket: WebSocket) -> None:
        connections = self._connections.get(user_id, [])
        if websocket in connections:
            connections.remove(websocket)
        if not connections:
            self._connections.pop(user_id, None)

    async def send_to_user(self, user_id: str, message: dict) -> None:
        for ws in self._connections.get(user_id, []):
            await ws.send_json(message)

    async def broadcast(self, message: dict) -> None:
        for connections in self._connections.values():
            for ws in connections:
                await ws.send_json(message)


connection_manager = ConnectionManager()
