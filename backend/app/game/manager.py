"""
مدیریت اتاق‌های بازی زنده (GameRoom) و صف جفت‌وجوی حریف (Matchmaking).

هر GameRoom یک نمونه‌ی Game (از game_engine) را نگه می‌دارد و دو
اتصال WebSocket (سفید و سیاه) را به هم مرتبط می‌کند. این کلاس هیچ
قانون بازی‌ای نمی‌شناسد — فقط پل بین WebSocket و Game واقعی است.

برای مقیاس تک-پروسه کافی است. برای مقیاس چند-اینستنسی، صف انتظار و
اتاق‌ها باید به یک store مشترک (Redis) منتقل شوند.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from fastapi import WebSocket

from app.game_engine.constants import PlayerColor
from app.game_engine.engine import EngineError
from app.game_engine.game import Game
from app.game_engine.mill_detector import MillCheckResult
from app.game_engine.rules import RulesViolation


@dataclass
class GameRoom:
    """یک نشست بازی زندهٔ دونفره؛ پل بین دو اتصال WebSocket و یک Game."""

    room_id: str
    game: Game
    sockets: dict[PlayerColor, WebSocket] = field(default_factory=dict)
    player_names: dict[PlayerColor, str] = field(default_factory=dict)

    def color_of(self, websocket: WebSocket) -> PlayerColor | None:
        for color, ws in self.sockets.items():
            if ws is websocket:
                return color
        return None

    async def broadcast(self, message: dict) -> None:
        """پیام را برای هر دو بازیکن حاضر در اتاق می‌فرستد."""
        for ws in self.sockets.values():
            await ws.send_json(message)

    async def send_to(self, color: PlayerColor, message: dict) -> None:
        ws = self.sockets.get(color)
        if ws is not None:
            await ws.send_json(message)

    def state_payload(self) -> dict:
        """نمای فعلی بازی برای ارسال به کلاینت‌ها (سازگار با UI)."""
        return {"type": "state", "room_id": self.room_id, **self.game.snapshot()}


class RoomManager:
    """صف انتظار برای matchmaking + نگه‌داری تمام اتاق‌های فعال."""

    def __init__(self) -> None:
        self._waiting: WebSocket | None = None
        self._waiting_name: str = ""
        self._rooms: dict[str, GameRoom] = {}
        self._room_of_socket: dict[WebSocket, str] = {}

    def room_for(self, websocket: WebSocket) -> GameRoom | None:
        room_id = self._room_of_socket.get(websocket)
        return self._rooms.get(room_id) if room_id else None

    async def join_queue(self, websocket: WebSocket, display_name: str) -> GameRoom | None:
        """بازیکن را وارد صف matchmaking می‌کند.

        اگر کسی از قبل منتظر باشد، بلافاصله یک GameRoom ساخته و هر دو
        طرف را به آن متصل می‌کند (و None برنمی‌گرداند به این بازیکن،
        بلکه خودِ متد به هر دو پیام "matched" می‌فرستد).

        Returns:
            GameRoom اگر بلافاصله جفت شد، وگرنه None (یعنی در صف ماند).
        """
        if self._waiting is None or self._waiting is websocket:
            self._waiting = websocket
            self._waiting_name = display_name
            await websocket.send_json({"type": "waiting_for_opponent"})
            return None

        opponent_ws = self._waiting
        opponent_name = self._waiting_name
        self._waiting = None
        self._waiting_name = ""

        room_id = str(uuid.uuid4())[:8]
        game = Game()  # انتخاب تصادفی بازیکن اول طبق طراحی game.py
        room = GameRoom(room_id=room_id, game=game)
        room.sockets = {PlayerColor.WHITE: opponent_ws, PlayerColor.BLACK: websocket}
        room.player_names = {PlayerColor.WHITE: opponent_name, PlayerColor.BLACK: display_name}

        self._rooms[room_id] = room
        self._room_of_socket[opponent_ws] = room_id
        self._room_of_socket[websocket] = room_id

        for color, ws in room.sockets.items():
            await ws.send_json(
                {
                    "type": "matched",
                    "room_id": room_id,
                    "your_color": color.value,
                    "opponent_name": room.player_names[color.opponent()],
                }
            )
        await room.broadcast(room.state_payload())
        return room

    def leave_queue(self, websocket: WebSocket) -> None:
        if self._waiting is websocket:
            self._waiting = None
            self._waiting_name = ""

    async def handle_disconnect(self, websocket: WebSocket) -> None:
        """وقتی یک بازیکن قطع می‌شود: از صف خارجش می‌کند و به حریفش (اگر در اتاق بود) اطلاع می‌دهد."""
        self.leave_queue(websocket)

        room = self.room_for(websocket)
        if room is None:
            return

        del self._room_of_socket[websocket]
        left_color = room.color_of(websocket)
        if left_color is not None:
            room.sockets.pop(left_color, None)
            await room.broadcast({"type": "opponent_disconnected"})

        if not room.sockets:
            self._rooms.pop(room.room_id, None)

    async def handle_move(self, websocket: WebSocket, payload: dict) -> None:
        """یک اقدام PLACE/MOVE/REMOVE دریافتی از کلاینت را روی Game واقعی اعمال می‌کند."""
        room = self.room_for(websocket)
        if room is None:
            await websocket.send_json({"type": "error", "message": "شما در هیچ بازی‌ای نیستید."})
            return

        mover_color = room.color_of(websocket)
        if mover_color is None or mover_color is not room.game.current_color:
            await websocket.send_json({"type": "error", "message": "الان نوبت شما نیست."})
            return

        action = payload.get("action")
        try:
            result: MillCheckResult | None = None
            if action == "place":
                result = room.game.place(int(payload["point"]))
            elif action == "move":
                result = room.game.move(int(payload["source"]), int(payload["destination"]))
            elif action == "remove":
                point = payload.get("point")
                room.game.remove(int(point) if point is not None else None)
            else:
                await websocket.send_json({"type": "error", "message": f"اقدام ناشناخته: {action}"})
                return
        except (RulesViolation, EngineError, ValueError, KeyError) as exc:
            await websocket.send_json({"type": "error", "message": str(exc)})
            return

        if result is not None and result.formed_any:
            await room.broadcast({"type": "mill_formed", "new_mills": result.new_mills})

        await room.broadcast(room.state_payload())

        if room.game.is_game_over:
            await room.broadcast({"type": "game_over", "result": room.game.result.name})

    async def handle_chat(self, websocket: WebSocket, payload: dict) -> None:
        """پیام چت را برای هر دو بازیکن حاضر در همان اتاق پخش می‌کند."""
        room = self.room_for(websocket)
        if room is None:
            return
        sender_color = room.color_of(websocket)
        await room.broadcast(
            {
                "type": "chat",
                "from": sender_color.value if sender_color else "unknown",
                "text": str(payload.get("text", ""))[:500],
            }
        )


room_manager = RoomManager()
