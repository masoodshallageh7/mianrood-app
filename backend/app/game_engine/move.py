# -----------------------------
# move.py — نمایش یک اقدام (Move) در بازی
#
# Move یک شیء داده‌ای غیرقابل‌تغییر (Immutable) است که «یک اقدام»
# را توصیف می‌کند: قرار دادن، جابه‌جایی یا حذف مهره. این کلاس هیچ
# منطق قانونی ندارد (آیا این اقدام مجاز است؟ آن تصمیم بر عهده‌ی
# rules.py است) — فقط تضمین می‌کند که خودِ داده از نظر ساختاری
# با نوع اقدام (ActionType) سازگار باشد.
#
# چرا Immutable؟ چون Move قرار است به‌عنوان گره در درخت جست‌وجوی
# AI (Minimax/Alpha-Beta) استفاده شود؛ تغییرناپذیری و پشتیبانی از
# equality/hash پیش‌نیاز ذخیره در مجموعه‌ها/دیکشنری‌های Transposition
# Table در آینده است.
# -----------------------------

from __future__ import annotations

from dataclasses import dataclass

from .constants import ActionType, PlayerColor, RemovalSource


class MoveError(Exception):
    """خطای ساختاری هنگام ساخت یک Move ناسازگار با نوع اقدام آن.

    مشابه BoardError و PlayerError، این استثنا به معنای نقض یک قانون
    بازی نیست، بلکه یعنی داده‌های ورودی برای نوع اقدام موردنظر
    ناقص یا اضافی هستند (مثلاً Move از نوع PLACE بدون `point`).
    """


@dataclass(frozen=True, slots=True)
class Move:
    """نمایش تغییرناپذیر یک اقدام واحد در بازی.

    این کلاس عمداً یک ساختار تخت (Flat) با فیلدهای اختیاری دارد
    (نه سه زیرکلاس جدا) تا استفاده از آن در rules.py/engine.py/ai.py
    با یک نوع واحد و قابل‌مقایسه ساده بماند. سازگاری فیلدها با نوع
    اقدام در `__post_init__` اعتبارسنجی می‌شود.

    Attributes:
        action: نوع اقدام (PLACE، MOVE یا REMOVE).
        color: رنگ بازیکنی که این اقدام را انجام می‌دهد.
        point: خانه‌ی هدف — برای PLACE (مقصد قرارگیری) و REMOVE
            (خانه‌ی مهره‌ی حذف‌شونده، فقط وقتی removal_source برابر
            BOARD باشد؛ برای حذف از استخر، point برابر None است).
        source: خانه‌ی مبدأ — فقط برای MOVE.
        destination: خانه‌ی مقصد — فقط برای MOVE.
        removal_source: مبدأ حذف (استخر یا صفحه) — فقط برای REMOVE.
    """

    action: ActionType
    color: PlayerColor
    point: int | None = None
    source: int | None = None
    destination: int | None = None
    removal_source: RemovalSource | None = None

    def __post_init__(self) -> None:
        """سازگاری ساختاری فیلدها را با نوع اقدام اعتبارسنجی می‌کند.

        Raises:
            MoveError: اگر فیلدهای پرشده با نوع `action` ناسازگار باشند.
        """
        validators = {
            ActionType.PLACE: self._validate_place,
            ActionType.MOVE: self._validate_move,
            ActionType.REMOVE: self._validate_remove,
        }
        validators[self.action]()

    def _validate_place(self) -> None:
        if self.point is None:
            raise MoveError("اقدام PLACE نیازمند مقدار point است.")
        if self.source is not None or self.destination is not None:
            raise MoveError("اقدام PLACE نباید source یا destination داشته باشد.")
        if self.removal_source is not None:
            raise MoveError("اقدام PLACE نباید removal_source داشته باشد.")

    def _validate_move(self) -> None:
        if self.source is None or self.destination is None:
            raise MoveError("اقدام MOVE نیازمند source و destination است.")
        if self.source == self.destination:
            raise MoveError("مبدأ و مقصد در اقدام MOVE نمی‌توانند یکسان باشند.")
        if self.point is not None:
            raise MoveError("اقدام MOVE نباید point داشته باشد.")
        if self.removal_source is not None:
            raise MoveError("اقدام MOVE نباید removal_source داشته باشد.")

    def _validate_remove(self) -> None:
        if self.removal_source is None:
            raise MoveError("اقدام REMOVE نیازمند removal_source است.")
        if self.source is not None or self.destination is not None:
            raise MoveError("اقدام REMOVE نباید source یا destination داشته باشد.")
        if self.removal_source is RemovalSource.BOARD and self.point is None:
            raise MoveError("حذف از صفحه (BOARD) نیازمند point است.")
        if self.removal_source is RemovalSource.RESERVE and self.point is not None:
            raise MoveError("حذف از استخر (RESERVE) نباید point داشته باشد.")

    # ---------------------------------------------------------
    # کارخانه‌های ساخت (Factory Methods) — روش پیشنهادی ساخت Move
    # ---------------------------------------------------------

    @classmethod
    def place(cls, point: int, color: PlayerColor) -> "Move":
        """یک Move از نوع PLACE می‌سازد: قرار دادن مهره از استخر روی `point`."""
        return cls(action=ActionType.PLACE, color=color, point=point)

    @classmethod
    def move(cls, source: int, destination: int, color: PlayerColor) -> "Move":
        """یک Move از نوع MOVE می‌سازد: جابه‌جایی مهره از `source` به `destination`."""
        return cls(action=ActionType.MOVE, color=color, source=source, destination=destination)

    @classmethod
    def remove_from_reserve(cls, color: PlayerColor) -> "Move":
        """یک Move از نوع REMOVE می‌سازد: حذف یک مهره از استخر حریف با رنگ `color`.

        نکته: `color` رنگ بازیکنی است که مهره‌اش حذف می‌شود (یعنی رنگ
        حریفِ بازیکنی که این اقدام را انجام داده)، نه رنگ حذف‌کننده.
        همین قرارداد در `remove_from_board` نیز برقرار است.
        """
        return cls(action=ActionType.REMOVE, color=color, removal_source=RemovalSource.RESERVE)

    @classmethod
    def remove_from_board(cls, point: int, color: PlayerColor) -> "Move":
        """یک Move از نوع REMOVE می‌سازد: حذف مهره‌ی روی خانه‌ی `point` با رنگ `color`."""
        return cls(
            action=ActionType.REMOVE,
            color=color,
            point=point,
            removal_source=RemovalSource.BOARD,
        )

    # ---------------------------------------------------------
    # سریالایز برای لاگ/دیباگ/API
    # ---------------------------------------------------------

    def to_dict(self) -> dict[str, str | int | None]:
        """نمایش ساده و قابل‌سریالایز این Move (برای لاگ یا ارسال به کلاینت)."""
        return {
            "action": self.action.name,
            "color": self.color.value,
            "point": self.point,
            "source": self.source,
            "destination": self.destination,
            "removal_source": self.removal_source.name if self.removal_source else None,
        }
