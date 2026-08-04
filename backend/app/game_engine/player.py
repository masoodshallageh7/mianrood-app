# -----------------------------
# player.py — موجودیت بازیکن (Player Entity)
#
# مسئولیت این ماژول فقط نگه‌داری وضعیت «استخر مهره‌های هنوز‌نگذاشته‌شده»
# (Reserve) هر بازیکن و ارائه‌ی پرس‌وجوهای مشتق‌شده از آن است.
#
# طبق قانون سفارشی این پروژه، «فاز» بازی یک مفهوم سراسری نیست، بلکه
# per-player است: هر بازیکن مستقل از حریفش، وقتی reserve_count او صفر
# شود وارد فاز MOVEMENT می‌شود (چون ممکن است حریف هنوز در حال قرار
# دادن مهره باشد در حالی که این بازیکن، بر اثر حذف‌شدن تمام مهره‌های
# استخرش توسط حریف، زودتر به فاز MOVEMENT (و احتمالاً حالت پرواز)
# برسد). این تصمیم طراحی مستقیماً از پاسخ تأییدشده‌ی کاربر می‌آید.
#
# Player هیچ ارجاعی به Board نگه نمی‌دارد (بدون وابستگی چرخشی)؛
# متدهایی که به تعداد مهره‌های روی صفحه نیاز دارند، Board را به‌عنوان
# پارامتر ورودی می‌گیرند (Dependency Injection موقت، نه ذخیره‌سازی).
# -----------------------------

from __future__ import annotations

from .board import Board
from .constants import (
    FLYING_THRESHOLD,
    MINIMUM_PIECES_TO_CONTINUE,
    PIECES_PER_PLAYER,
    GamePhase,
    PlayerColor,
)


class PlayerError(Exception):
    """خطای پایه برای عملیات نامعتبر روی وضعیت یک بازیکن.

    مشابه BoardError، این استثنا نقض یک قانون بازی نیست؛ نشان‌دهنده‌ی
    درخواست عملیاتی است که از نظر وضعیت داخلی بازیکن بی‌معناست
    (مثلاً کم کردن از استخر خالی).
    """


class Player:
    """نماینده‌ی یک بازیکن و وضعیت استخر مهره‌های او.

    Attributes:
        color: رنگ این بازیکن (WHITE یا BLACK).
        reserve_count: تعداد مهره‌های هنوز‌نگذاشته‌شده‌ی این بازیکن.
    """

    def __init__(self, color: PlayerColor, reserve_count: int = PIECES_PER_PLAYER) -> None:
        """یک بازیکن جدید با استخر کامل مهره می‌سازد.

        Args:
            color: رنگ بازیکن.
            reserve_count: تعداد اولیه‌ی مهره‌های استخر (پیش‌فرض: کل مهره‌ها).
        """
        self.color: PlayerColor = color
        self.reserve_count: int = reserve_count

    # ---------------------------------------------------------
    # پرس‌وجوهای مستقل از Board
    # ---------------------------------------------------------

    @property
    def has_reserve(self) -> bool:
        """آیا این بازیکن هنوز مهره‌ای در استخر (هنوز‌نگذاشته) دارد."""
        return self.reserve_count > 0

    @property
    def phase(self) -> GamePhase:
        """فاز فعلی این بازیکن به‌صورت مستقل از حریف.

        تا وقتی استخر خالی نشده، بازیکن در فاز PLACEMENT است؛
        به‌محض خالی شدن استخر (چه با قرار دادن، چه با حذف‌شدن توسط
        حریف)، بازیکن وارد فاز MOVEMENT می‌شود.
        """
        return GamePhase.PLACEMENT if self.has_reserve else GamePhase.MOVEMENT

    # ---------------------------------------------------------
    # جهش‌های استخر (Mutators)
    # ---------------------------------------------------------

    def place_from_reserve(self) -> None:
        """یک مهره از استخر خارج می‌کند (چون خود بازیکن آن را روی صفحه گذاشت).

        Raises:
            PlayerError: اگر استخر از قبل خالی باشد.
        """
        self._consume_one("استخر خالی است؛ مهره‌ای برای قرار دادن باقی نمانده")

    def remove_reserve_piece(self) -> None:
        """یک مهره از استخر این بازیکن حذف می‌کند (چون حریف آن را حذف کرد).

        طبق قانون سفارشی این پروژه، این متد اولین مسیر حذف مهره پس از
        تشکیل دوز است و باید پیش از هر حذفی از روی صفحه فراخوانی شود.

        Raises:
            PlayerError: اگر استخر از قبل خالی باشد (یعنی باید از
                روی صفحه حذف شود، نه از استخر).
        """
        self._consume_one("استخر این بازیکن خالی است؛ حذف باید از روی صفحه انجام شود")

    def _consume_one(self, error_message: str) -> None:
        """یک واحد از استخر کم می‌کند؛ منطق مشترک دو عملیات بالا.

        Args:
            error_message: پیام خطا در صورت خالی بودن استخر.

        Raises:
            PlayerError: اگر reserve_count از قبل صفر باشد.
        """
        if self.reserve_count <= 0:
            raise PlayerError(error_message)
        self.reserve_count -= 1

    # ---------------------------------------------------------
    # پرس‌وجوهای وابسته به Board (board به‌صورت پارامتر تزریق می‌شود)
    # ---------------------------------------------------------

    def board_count(self, board: Board) -> int:
        """تعداد مهره‌های این بازیکن که در حال حاضر روی صفحه هستند."""
        return board.count_of(self.color)

    def total_remaining(self, board: Board) -> int:
        """مجموع مهره‌های این بازیکن: استخر + روی صفحه.

        این عدد، معیار اصلی برای تشخیص فعال‌سازی حالت پرواز و
        همچنین شرط باخت است (نه فقط تعداد مهره‌های روی صفحه).
        """
        return self.reserve_count + self.board_count(board)

    def is_flying(self, board: Board) -> bool:
        """آیا این بازیکن در حال حاضر در حالت پرواز است.

        طبق قانون سفارشی این پروژه، این حالت صرفاً بر اساس مجموع
        مهره‌های باقی‌مانده (استخر + صفحه) تعیین می‌شود و می‌تواند
        حتی پیش از پایان فاز PLACEMENT (برای این بازیکن) رخ دهد.
        """
        return self.total_remaining(board) <= FLYING_THRESHOLD

    def is_defeated(self, board: Board) -> bool:
        """آیا این بازیکن طبق شرط پایان بازی باخته است.

        باخت زمانی رخ می‌دهد که مجموع مهره‌های باقی‌مانده (استخر +
        صفحه) کمتر از حد نصاب مجاز برای ادامه‌ی بازی باشد.
        """
        return self.total_remaining(board) < MINIMUM_PIECES_TO_CONTINUE

    def __repr__(self) -> str:
        return f"Player(color={self.color.value}, reserve={self.reserve_count})"
