# -----------------------------
# game.py — Facade عمومی بازی (نقطه‌ی ورود پیشنهادی برای مصرف‌کننده‌ها)
#
# Game هیچ قانون یا منطق State Machine جدیدی ندارد؛ صرفاً یک لایه‌ی
# نازک روی Engine است که دو چیز اضافه می‌کند:
#   ۱. انتخاب تصادفی بازیکن شروع‌کننده (طبق تأیید کاربر) — این کار
#      عمداً در Engine نیست تا Engine کاملاً deterministic و قابل‌تست
#      با یک first_player مشخص باقی بماند؛ تصادفی‌بودن مسئولیت این
#      لایه‌ی بالاتر است.
#   ۲. تاریخچه‌ی کامل بازی (لیست Move ها) برای بازپخش/لاگ/UI.
#
# مصرف‌کننده‌های بیرونی (UI، API، و در آینده AI) باید ترجیحاً فقط با
# همین کلاس کار کنند، نه مستقیم با Engine — مگر برای سناریوهای
# پیشرفته‌ی شبیه‌سازی که ai.py مسئول طراحی مکانیزم خودش خواهد بود.
# -----------------------------

from __future__ import annotations

import random

from .board import Board
from .constants import GameResult, GameState, PlayerColor
from .engine import Engine
from .mill_detector import MillCheckResult
from .move import Move
from .player import Player


class Game:
    """Facade عمومی یک نشست کامل بازی «دوز ۱۲ مهره‌ای».

    این کلاس نقطه‌ی ورود پیشنهادی برای هر مصرف‌کننده‌ای (رابط کاربری،
    API شبکه، یا در آینده موتور AI) است. تمام متدهای جهش‌دهنده
    (`place`، `move`، `remove`) دقیقاً به همان اقدام معادل روی
    `Engine` واگذار می‌شوند و در صورت موفقیت، در تاریخچه ثبت می‌شوند.
    """

    def __init__(
        self,
        first_player: PlayerColor | None = None,
        rng: random.Random | None = None,
    ) -> None:
        """یک نشست جدید بازی می‌سازد.

        Args:
            first_player: اگر مشخص شود، همان بازیکن نوبت اول را دارد
                (مفید برای تست‌های deterministic). اگر None باشد،
                طبق قانون تأییدشده، به‌صورت تصادفی انتخاب می‌شود.
            rng: منبع تصادفی قابل‌تزریق (Dependency Injection)، فقط
                برای انتخاب بازیکن اول استفاده می‌شود. اگر داده نشود،
                یک `random.Random()` جدید ساخته می‌شود. تزریق این
                پارامتر امکان تست قطعی رفتار تصادفی را فراهم می‌کند.
        """
        if first_player is not None:
            chosen_first = first_player
        else:
            source = rng if rng is not None else random.Random()
            chosen_first = source.choice((PlayerColor.WHITE, PlayerColor.BLACK))

        self._engine: Engine = Engine(first_player=chosen_first)
        self._history: list[Move] = []

    # ---------------------------------------------------------
    # پرس‌وجوهای عمومی (Read-only) — نمای بیرونی وضعیت بازی
    # ---------------------------------------------------------

    @property
    def state(self) -> GameState:
        """حالت فعلی State Machine (PLACE، MOVE، REMOVE یا GAME_OVER)."""
        return self._engine.state

    @property
    def result(self) -> GameResult:
        """نتیجه‌ی نهایی بازی؛ تا پایان نیافتن، IN_PROGRESS است."""
        return self._engine.result

    @property
    def current_color(self) -> PlayerColor:
        """رنگ بازیکنی که الان نوبت اوست."""
        return self._engine.current_color

    @property
    def current_player(self) -> Player:
        """شیء Player بازیکنی که الان نوبت اوست."""
        return self._engine.current_player

    @property
    def pending_removals(self) -> int:
        """تعداد حذف‌های باقی‌مانده در توالی حذف فعلی."""
        return self._engine.pending_removals

    @property
    def is_game_over(self) -> bool:
        """آیا بازی به پایان رسیده است."""
        return self._engine.is_game_over

    @property
    def board(self) -> Board:
        """صفحه‌ی فعلی بازی.

        هشدار: این ارجاع مستقیم به شیء داخلی Engine است. مصرف‌کننده‌ها
        باید فقط از آن برای خواندن استفاده کنند (`occupant_of`،
        `empty_points` و ...)؛ هرگونه جهش مستقیم روی آن (به‌جای
        فراخوانی `place`/`move`/`remove` همین کلاس) وضعیت بازی را با
        تاریخچه و شمارنده‌های Engine ناهماهنگ می‌کند.
        """
        return self._engine.board

    @property
    def history(self) -> tuple[Move, ...]:
        """تاریخچه‌ی کامل و غیرقابل‌تغییر تمام اقدام‌های موفق این بازی، به‌ترتیب وقوع."""
        return tuple(self._history)

    def legal_actions(self) -> tuple[Move, ...]:
        """اقدام‌های مجاز فعلی — هوک مستقیم برای AI (بدون واسطه‌ی اضافه)."""
        return self._engine.legal_actions()

    # ---------------------------------------------------------
    # اقدام‌های جهش‌دهنده — واسط عمومی پیشنهادی برای بازی
    # ---------------------------------------------------------

    def place(self, point: int) -> MillCheckResult:
        """مهره‌ی بازیکن جاری را در `point` می‌گذارد و در تاریخچه ثبت می‌کند.

        Raises:
            EngineError: اگر حالت فعلی PLACE نباشد.
            RulesViolation: اگر خود اقدام طبق قوانین بازی نامعتبر باشد.
        """
        mover_color = self._engine.current_color
        result = self._engine.submit_placement(point)
        self._history.append(Move.place(point, mover_color))
        return result

    def move(self, source: int, destination: int) -> MillCheckResult:
        """مهره‌ی بازیکن جاری را از `source` به `destination` جابه‌جا می‌کند و در تاریخچه ثبت می‌کند.

        Raises:
            EngineError: اگر حالت فعلی MOVE نباشد.
            RulesViolation: اگر خود اقدام طبق قوانین بازی نامعتبر باشد.
        """
        mover_color = self._engine.current_color
        result = self._engine.submit_movement(source, destination)
        self._history.append(Move.move(source, destination, mover_color))
        return result

    def remove(self, point: int | None = None) -> Move:
        """یک حذف واحد از حریف را اعمال می‌کند و در تاریخچه ثبت می‌کند.

        Args:
            point: شماره‌خانه‌ی مهره‌ی حذف‌شونده (فقط اگر مبدأ حذف فعلی
                صفحه باشد، طبق `legal_actions()`)؛ برای حذف از استخر
                باید None بماند.

        Raises:
            EngineError: اگر حالت فعلی REMOVE نباشد.
            RulesViolation: اگر `point` با گزینه‌های مجاز فعلی سازگار نباشد.
        """
        applied_move = self._engine.submit_removal(point)
        self._history.append(applied_move)
        return applied_move

    # ---------------------------------------------------------
    # سریالایز برای UI/API/لاگ
    # ---------------------------------------------------------

    def snapshot(self) -> dict[str, object]:
        """نمای کامل و قابل‌سریالایز از وضعیت لحظه‌ای بازی.

        برای ارسال به کلاینت (مثلاً یک پاسخ JSON در API) یا لاگ کردن
        مناسب است؛ شامل وضعیت صفحه، استخر هر دو بازیکن، نوبت، حالت
        State Machine، نتیجه و طول تاریخچه.
        """
        return {
            "board": self._engine.board.snapshot(),
            "white_reserve": self._engine.white.reserve_count,
            "black_reserve": self._engine.black.reserve_count,
            "current_color": self._engine.current_color.value,
            "state": self._engine.state.name,
            "result": self._engine.result.name,
            "pending_removals": self._engine.pending_removals,
            "moves_without_removal": self._engine.moves_without_removal,
            "history_length": len(self._history),
        }

    def __repr__(self) -> str:
        return (
            f"Game(state={self.state.name}, turn={self.current_color.value}, "
            f"result={self.result.name}, moves={len(self._history)})"
        )
