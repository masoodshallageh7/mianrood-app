# -----------------------------
# board.py — مدل ساختاری صفحه‌ی بازی (Graph Model)
#
# مسئولیت این ماژول فقط نگه‌داری وضعیت خانه‌ها و ساختار گراف صفحه است.
# هیچ قانونی (آیا این جابه‌جایی مجاز است؟ آیا این حذف مجاز است؟) اینجا
# پیاده‌سازی نمی‌شود — آن منطق در rules.py قرار دارد (Single Responsibility).
#
# Board فقط تضمین می‌کند وضعیت داخلی‌اش هرگز به‌صورت ساختاری نامعتبر
# نشود (مثلاً قرار دادن دو مهره روی یک خانه)، اما تشخیص "قانونی بودن"
# یک حرکت از منظر قوانین بازی، وظیفه‌ی این ماژول نیست.
# -----------------------------

from __future__ import annotations

from dataclasses import dataclass, field

from .constants import ADJACENCY, BOARD_POINT_COUNT, PlayerColor


@dataclass
class Point:
    """نماینده‌ی یک خانه روی صفحه.

    Attributes:
        index: شماره‌ی یکتای خانه (۰ تا ۲۳).
        neighbors: تاپل شماره‌خانه‌های همسایه‌ی مستقیم (روی خط متصل).
        occupant: رنگ بازیکنی که در حال حاضر این خانه را اشغال کرده،
            یا None اگر خانه خالی باشد.
    """

    index: int
    neighbors: tuple[int, ...]
    occupant: PlayerColor | None = field(default=None)

    @property
    def is_empty(self) -> bool:
        """آیا این خانه در حال حاضر خالی است."""
        return self.occupant is None


class BoardError(Exception):
    """خطای پایه برای عملیات ساختاری نامعتبر روی صفحه.

    این استثنا به معنای نقض یک قانون بازی نیست؛ به معنای درخواست
    عملیاتی است که از نظر ساختار داده (مثلاً قرار دادن مهره روی
    خانه‌ی اشغال‌شده) بی‌معناست. لایه‌ی rules.py مسئول جلوگیری از
    رسیدن به این حالت با اعتبارسنجی پیشینی است.
    """


class Board:
    """مدل گراف صفحه‌ی بازی «دوز ۱۲ مهره‌ای».

    این کلاس تنها مسئول نگه‌داری وضعیت اشغال خانه‌ها و ارائه‌ی
    پرس‌وجوهای ساختاری (همسایه‌ها، خانه‌های خالی و ...) است.
    توپولوژی صفحه مستقیماً از constants.ADJACENCY خوانده می‌شود؛
    هیچ قانون بازی در این کلاس Hard-Code نشده است.
    """

    def __init__(self) -> None:
        """یک صفحه‌ی خالی بر اساس توپولوژی تعریف‌شده در constants می‌سازد."""
        self._points: dict[int, Point] = {
            index: Point(index=index, neighbors=neighbors)
            for index, neighbors in ADJACENCY.items()
        }
        if len(self._points) != BOARD_POINT_COUNT:
            raise BoardError(
                f"توپولوژی صفحه نامعتبر است: انتظار {BOARD_POINT_COUNT} خانه، "
                f"دریافت شد {len(self._points)} خانه."
            )

    # ---------------------------------------------------------
    # پرس‌وجوهای ساختاری (Read-only)
    # ---------------------------------------------------------

    def neighbors_of(self, point: int) -> tuple[int, ...]:
        """همسایه‌های مستقیم یک خانه را برمی‌گرداند.

        Args:
            point: شماره‌ی خانه‌ی موردنظر.

        Returns:
            tuple[int, ...]: شماره‌خانه‌های همسایه.

        Raises:
            BoardError: اگر شماره‌خانه خارج از بازه‌ی معتبر باشد.
        """
        self._validate_point(point)
        return self._points[point].neighbors

    def is_adjacent(self, point_a: int, point_b: int) -> bool:
        """آیا دو خانه مستقیماً به هم متصل‌اند (روی یک خط، بدون واسطه)."""
        self._validate_point(point_a)
        self._validate_point(point_b)
        return point_b in self._points[point_a].neighbors

    def occupant_of(self, point: int) -> PlayerColor | None:
        """رنگ اشغال‌کننده‌ی یک خانه، یا None اگر خالی باشد."""
        self._validate_point(point)
        return self._points[point].occupant

    def is_empty(self, point: int) -> bool:
        """آیا خانه‌ی موردنظر در حال حاضر خالی است."""
        self._validate_point(point)
        return self._points[point].is_empty

    def all_points(self) -> tuple[int, ...]:
        """شماره‌ی تمام خانه‌های صفحه (۰ تا ۲۳) به ترتیب صعودی."""
        return tuple(sorted(self._points.keys()))

    def empty_points(self) -> tuple[int, ...]:
        """شماره‌ی تمام خانه‌های خالی صفحه."""
        return tuple(p.index for p in self._points.values() if p.is_empty)

    def points_of(self, color: PlayerColor) -> tuple[int, ...]:
        """شماره‌ی تمام خانه‌هایی که در حال حاضر توسط `color` اشغال شده‌اند."""
        return tuple(
            p.index for p in self._points.values() if p.occupant is color
        )

    def count_of(self, color: PlayerColor) -> int:
        """تعداد مهره‌های `color` که در حال حاضر روی صفحه هستند."""
        return len(self.points_of(color))

    # ---------------------------------------------------------
    # جهش‌های ساختاری (Mutators)
    # ---------------------------------------------------------
    # این متدها فقط یکپارچگی ساختاری را تضمین می‌کنند (مثلاً عدم
    # بازنویسی یک خانه‌ی اشغال‌شده). تصمیم‌گیری درباره‌ی "آیا طبق
    # قوانین بازی مجاز است؟" بر عهده‌ی rules.py است که باید پیش از
    # فراخوانی این متدها، اعتبارسنجی قانونی را انجام داده باشد.

    def place(self, point: int, color: PlayerColor) -> None:
        """یک مهره از رنگ `color` روی خانه‌ی خالی `point` قرار می‌دهد.

        Args:
            point: شماره‌ی خانه‌ی مقصد.
            color: رنگ مهره‌ای که قرار داده می‌شود.

        Raises:
            BoardError: اگر خانه از قبل اشغال شده باشد.
        """
        self._validate_point(point)
        target = self._points[point]
        if not target.is_empty:
            raise BoardError(f"خانه‌ی {point} از قبل اشغال شده است.")
        target.occupant = color

    def remove(self, point: int) -> PlayerColor:
        """مهره‌ی روی خانه‌ی `point` را حذف کرده و رنگ آن را برمی‌گرداند.

        Args:
            point: شماره‌ی خانه‌ای که مهره‌اش باید حذف شود.

        Returns:
            PlayerColor: رنگ مهره‌ای که حذف شد.

        Raises:
            BoardError: اگر خانه از قبل خالی باشد.
        """
        self._validate_point(point)
        target = self._points[point]
        if target.is_empty:
            raise BoardError(f"خانه‌ی {point} خالی است؛ مهره‌ای برای حذف وجود ندارد.")
        removed_color = target.occupant
        target.occupant = None
        assert removed_color is not None  # برای type-checker؛ در عمل همیشه صادق است
        return removed_color

    def move_piece(self, source: int, destination: int) -> None:
        """مهره‌ی روی `source` را به خانه‌ی خالی `destination` منتقل می‌کند.

        این متد فقط یک عملیات ترکیبی remove+place با حفظ رنگ است و
        هیچ اعتبارسنجی همسایگی/قانون پرواز انجام نمی‌دهد — آن بررسی
        باید پیشاپیش در rules.py انجام شده باشد.

        Args:
            source: شماره‌ی خانه‌ی مبدأ (باید اشغال‌شده باشد).
            destination: شماره‌ی خانه‌ی مقصد (باید خالی باشد).

        Raises:
            BoardError: اگر مبدأ خالی یا مقصد اشغال‌شده باشد.
        """
        self._validate_point(source)
        self._validate_point(destination)
        color = self.remove(source)
        try:
            self.place(destination, color)
        except BoardError:
            # بازگردانی وضعیت مبدأ در صورت شکست، برای حفظ یکپارچگی صفحه
            self._points[source].occupant = color
            raise

    # ---------------------------------------------------------
    # شبیه‌سازی و کپی (برای موتور AI در آینده)
    # ---------------------------------------------------------

    def clone(self) -> "Board":
        """یک کپی مستقل (Deep Copy) از وضعیت فعلی صفحه می‌سازد.

        این متد پیش‌نیاز الگوریتم‌های جست‌وجوی درخت بازی (Minimax،
        Alpha-Beta Pruning) است: AI می‌تواند حرکات فرضی را روی یک
        نسخه‌ی شبیه‌سازی‌شده امتحان کند بدون آن‌که وضعیت واقعی بازی
        دست‌خورده شود.

        Returns:
            Board: نمونه‌ی جدید و مستقل با همان وضعیت اشغال خانه‌ها.
        """
        cloned = Board.__new__(Board)
        cloned._points = {
            index: Point(index=p.index, neighbors=p.neighbors, occupant=p.occupant)
            for index, p in self._points.items()
        }
        return cloned

    def snapshot(self) -> dict[int, str | None]:
        """نمایش ساده و قابل‌سریالایز از وضعیت صفحه (برای لاگ/API/دیباگ).

        Returns:
            dict[int, str | None]: نگاشت شماره‌خانه به مقدار رنگ
                ("white"/"black") یا None برای خانه‌ی خالی.
        """
        return {
            index: (p.occupant.value if p.occupant is not None else None)
            for index, p in self._points.items()
        }

    # ---------------------------------------------------------
    # داخلی
    # ---------------------------------------------------------

    def _validate_point(self, point: int) -> None:
        """اعتبارسنجی این‌که شماره‌خانه در بازه‌ی معتبر صفحه است.

        Raises:
            BoardError: اگر شماره‌خانه در گراف صفحه وجود نداشته باشد.
        """
        if point not in self._points:
            raise BoardError(f"شماره‌خانه‌ی نامعتبر: {point}")

    def __repr__(self) -> str:
        occupied = sum(1 for p in self._points.values() if not p.is_empty)
        return f"Board(occupied={occupied}/{BOARD_POINT_COUNT})"
