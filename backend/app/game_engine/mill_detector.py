# -----------------------------
# mill_detector.py — تشخیص دوز (Mill Detection)
#
# مسئولیت این ماژول فقط «خواندن» وضعیت Board و تشخیص دوزهای کامل/جدید
# است؛ هیچ تغییری در Board یا Player اعمال نمی‌کند (Pure / Read-Only).
#
# نکته‌ی طراحی کلیدی — چرا نیازی به «snapshot قبل از حرکت» نیست:
#   هر اقدام (چه PLACE چه مقصدِ MOVE) فقط روی یک خانه‌ی از قبل خالی
#   انجام می‌شود (این پیش‌شرط توسط Board.place تضمین می‌شود). بنابراین
#   هر خط دوزی که از آن خانه عبور می‌کند، پیش از این اقدام «کامل»
#   نبوده (چون یکی از سه خانه‌اش خالی بوده است). در نتیجه: هر خط دوزی
#   که بلافاصله پس از این اقدام از میان خانه‌ی تغییریافته عبور کند و
#   کامل باشد، قطعاً «جدید» است — نیازی به مقایسه با وضعیت پیشین کل
#   صفحه نیست، فقط کافی است خطوط عبوری از همان یک خانه بررسی شوند.
#
#   همین رفتار به‌طور طبیعی از «نوسان دوز» (Swinging Mill) هم پشتیبانی
#   می‌کند: اگر مهره‌ای از یک دوز خارج و در نوبت بعد به همان خانه
#   بازگردد، لحظه‌ی قبل از بازگشت آن خط دوز نیست (چون یک خانه‌اش خالی
#   بوده)، پس تشکیل مجدد آن به‌درستی «جدید» محاسبه می‌شود.
# -----------------------------

from __future__ import annotations

from dataclasses import dataclass

from .board import Board
from .constants import MILLS, PlayerColor

Mill = tuple[int, int, int]

# نگاشت پیش‌محاسبه‌شده‌ی هر خانه به تمام خطوط دوزی که از آن عبور می‌کنند.
# چون MILLS در constants.py ثابت و کوچک است (۲۰ خط)، این نگاشت فقط
# یک‌بار در زمان import ساخته می‌شود (نه در هر فراخوانی) تا از پویش
# تکراری کل لیست MILLS در حلقه‌های بازی جلوگیری شود.
_MILLS_BY_POINT: dict[int, tuple[Mill, ...]] = {
    point: tuple(mill for mill in MILLS if point in mill)
    for point in {p for mill in MILLS for p in mill}
}


@dataclass(frozen=True, slots=True)
class MillCheckResult:
    """خروجی یک بررسی تشخیص دوز پس از یک اقدام مشخص.

    Attributes:
        new_mills: تاپلی از خطوط دوزی که دقیقاً بر اثر آخرین اقدام
            تازه تشکیل شده‌اند (نه دوزهای قبلاً موجود).
    """

    new_mills: tuple[Mill, ...]

    @property
    def new_mill_count(self) -> int:
        """تعداد دوزهای جدید تشکیل‌شده."""
        return len(self.new_mills)

    @property
    def removable_piece_count(self) -> int:
        """تعداد مهره‌هایی که بازیکن مجاز به حذف است.

        طبق قانون این پروژه، هر دوز جدید دقیقاً یک مجوز حذف می‌دهد؛
        بنابراین این مقدار همیشه برابر تعداد دوزهای جدید است.
        """
        return self.new_mill_count

    @property
    def formed_any(self) -> bool:
        """آیا حداقل یک دوز جدید تشکیل شده است."""
        return self.new_mill_count > 0


class MillDetector:
    """تشخیص‌دهنده‌ی بدون‌حالت (Stateless) دوزهای کامل/جدید روی صفحه.

    تمام متدهای این کلاس فقط Board را می‌خوانند و هیچ وضعیت داخلی
    نگه نمی‌دارند؛ به همین دلیل به‌صورت `staticmethod` تعریف شده‌اند
    و نیازی به نمونه‌سازی (instantiate) این کلاس نیست.
    """

    @staticmethod
    def mills_through(point: int) -> tuple[Mill, ...]:
        """تمام خطوط دوز معتبری که از `point` عبور می‌کنند را برمی‌گرداند.

        Args:
            point: شماره‌ی خانه‌ی موردنظر.

        Returns:
            tuple[Mill, ...]: خطوط دوزی که این خانه عضوی از آن‌هاست
                (ممکن است خالی باشد اگر خانه در هیچ خطی نباشد؛ در این
                صفحه چنین حالتی رخ نمی‌دهد چون همه‌ی ۲۴ خانه حداقل
                در یک خط دوز حضور دارند).
        """
        return _MILLS_BY_POINT.get(point, ())

    @staticmethod
    def is_mill_complete(board: Board, mill: Mill, color: PlayerColor) -> bool:
        """آیا هر سه خانه‌ی `mill` توسط `color` اشغال شده‌اند."""
        return all(board.occupant_of(p) is color for p in mill)

    @staticmethod
    def active_mills(board: Board, color: PlayerColor) -> tuple[Mill, ...]:
        """تمام خطوط دوزی که در حال حاضر به‌طور کامل توسط `color` اشغال شده‌اند.

        این متد صرفاً وضعیت لحظه‌ای را می‌خواند و تمایزی بین دوز
        «جدید» و «قدیمی» قائل نمی‌شود — برای آن از `detect_new_mills`
        استفاده کنید. کاربرد اصلی این متد، تعیین این است که آیا یک
        مهره‌ی مشخص «داخل دوز» هست یا نه (برای قانون محافظت از دوز
        در rules.py).
        """
        return tuple(mill for mill in MILLS if MillDetector.is_mill_complete(board, mill, color))

    @staticmethod
    def is_point_protected(board: Board, point: int, color: PlayerColor) -> bool:
        """آیا مهره‌ی روی `point` در حال حاضر داخل یک دوز کامل است.

        این متد مستقیماً توسط rules.py برای اجرای قانون «در حالت
        عادی نمی‌توان مهره‌ی داخل دوز را حذف کرد» استفاده می‌شود.

        Args:
            board: وضعیت فعلی صفحه.
            point: خانه‌ای که می‌خواهیم بررسی کنیم.
            color: رنگ مالک مهره‌ی روی آن خانه.

        Returns:
            bool: True اگر حداقل یکی از خطوط دوز عبوری از `point`
                به‌طور کامل توسط `color` اشغال شده باشد.
        """
        return any(
            MillDetector.is_mill_complete(board, mill, color)
            for mill in MillDetector.mills_through(point)
        )

    @staticmethod
    def detect_new_mills(board: Board, changed_point: int, color: PlayerColor) -> MillCheckResult:
        """دوزهای تازه‌تشکیل‌شده بر اثر قرار گرفتن/رسیدن مهره به `changed_point` را می‌یابد.

        این تابع باید بلافاصله پس از یک PLACE یا مقصدِ یک MOVE
        فراخوانی شود (یعنی پس از این‌که Board.place روی همان خانه
        اجرا شده باشد). طبق استدلال بالای فایل، بررسی محدود به
        خطوط عبوری از همین یک خانه، به‌تنهایی برای تشخیص «جدید بودن»
        کافی است.

        Args:
            board: وضعیت فعلی صفحه (پس از اعمال اقدام).
            changed_point: خانه‌ای که مهره تازه در آن قرار گرفته است.
            color: رنگ مهره‌ای که تازه قرار گرفته.

        Returns:
            MillCheckResult: شامل لیست دوزهای جدید و مشتقات آن
                (تعداد دوز، تعداد مهره‌ی قابل حذف).
        """
        candidates = MillDetector.mills_through(changed_point)
        formed = tuple(
            mill for mill in candidates
            if MillDetector.is_mill_complete(board, mill, color)
        )
        return MillCheckResult(new_mills=formed)
