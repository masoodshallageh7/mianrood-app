# -----------------------------
# rules.py — موتور قوانین (Rule Engine)
#
# این ماژول قلب منطق بازی است: تصمیم می‌گیرد یک اقدام مجاز است یا نه،
# و در صورت مجاز بودن، آن را با ترکیب Board + Player + MillDetector
# اعمال می‌کند. تمام قوانین سفارشی این پروژه (اولویت حذف از استخر،
# پرواز زودهنگام per-player، محافظت از مهره‌ی داخل دوز) دقیقاً همین‌جا
# و فقط همین‌جا پیاده‌سازی شده‌اند — نه در Board، نه در Engine.
#
# چرا اعمال (Apply) هم اینجاست، نه فقط اعتبارسنجی؟
#   Board و Player از قبل جهش‌های امن (place/remove/move_piece و
#   place_from_reserve/remove_reserve_piece) را ارائه می‌دهند. Rules
#   این جهش‌ها را فقط پس از اعتبارسنجی کامل فراخوانی می‌کند. این یعنی
#   engine.py (State Machine) هیچ قانونی را نمی‌شناسد و فقط نتیجه‌ی
#   ساختاریافته‌ی Rules را می‌خواند — طبق اصل Open/Closed، تغییر یک
#   قانون فقط rules.py را دست می‌زند، نه engine.py را.
# -----------------------------

from __future__ import annotations

from dataclasses import dataclass

from .board import Board
from .constants import DRAW_MOVE_LIMIT, GamePhase, PlayerColor, RemovalSource
from .mill_detector import MillCheckResult, MillDetector
from .move import Move
from .player import Player


class RulesViolation(Exception):
    """خطای نقض یک قانون بازی (نه یک خطای ساختاری داده).

    برخلاف BoardError/PlayerError/MoveError که نشان‌دهنده‌ی داده‌ی
    بی‌معنی هستند، RulesViolation یعنی داده از نظر ساختاری معتبر است
    اما طبق قوانین بازی مجاز نیست (مثلاً حرکت به خانه‌ی غیرهمسایه در
    حالت غیرپرواز).
    """


@dataclass(frozen=True, slots=True)
class RemovalOptions:
    """گزینه‌های مجاز برای یک عملیات حذف مشخص، طبق اولویت استخر/صفحه.

    Attributes:
        source: مبدأ حذف — RESERVE اگر حریف هنوز مهره‌ی نگذاشته دارد
            (اولویت اول، طبق قانون سفارشی این پروژه)، وگرنه BOARD.
        board_points: فقط وقتی source برابر BOARD باشد پر می‌شود؛
            شماره‌خانه‌های مجاز برای حذف (با رعایت قانون محافظت از
            دوز، یا آزاد اگر همه‌ی مهره‌های باقی‌مانده داخل دوز باشند).
    """

    source: RemovalSource
    board_points: tuple[int, ...] = ()

    @property
    def is_forced_single_choice(self) -> bool:
        """آیا فقط یک گزینه‌ی بدون‌انتخاب وجود دارد (حذف از استخر).

        چون مهره‌های استخر یکسان و بدون‌شماره‌اند، حذف از استخر نیازی
        به انتخاب خانه‌ی خاصی ندارد — فقط یک تأیید ساده کافی است.
        """
        return self.source is RemovalSource.RESERVE


class Rules:
    """موتور قوانین بدون‌حالت (Stateless) بازی «دوز ۱۲ مهره‌ای».

    تمام متدها `staticmethod` هستند؛ این کلاس هیچ وضعیتی بین دو
    فراخوانی نگه نمی‌دارد. شمارنده‌های سطح‌بازی (مثل تعداد حرکت
    متوالی بدون حذف، برای قانون تساوی) به‌عمد اینجا نیست — آن‌ها
    وضعیت یک نشست کامل بازی هستند و در game.py نگه‌داری می‌شوند؛
    Rules فقط یک تابع خالص برای تفسیر آن شمارنده ارائه می‌دهد.
    """

    # ===========================================================
    # مرحله‌ی اول — قرار دادن مهره (PLACE)
    # ===========================================================

    @staticmethod
    def validate_placement(board: Board, player: Player, point: int) -> None:
        """اعتبارسنجی این‌که قرار دادن مهره در `point` توسط `player` مجاز است.

        Raises:
            RulesViolation: اگر بازیکن استخر خالی داشته باشد یا خانه
                از قبل اشغال شده باشد.
        """
        if not player.has_reserve:
            raise RulesViolation(
                f"بازیکن {player.color.value} استخر خالی دارد و باید حرکت (MOVE) انجام دهد، نه PLACE."
            )
        if not board.is_empty(point):
            raise RulesViolation(f"خانه‌ی {point} خالی نیست؛ نمی‌توان مهره‌ی جدید در آن گذاشت.")

    @staticmethod
    def apply_placement(board: Board, player: Player, point: int) -> MillCheckResult:
        """قرار دادن مهره را پس از اعتبارسنجی اعمال می‌کند و نتیجه‌ی تشخیص دوز را برمی‌گرداند.

        Args:
            board: صفحه‌ی بازی (به‌صورت درجا تغییر می‌کند).
            player: بازیکنی که مهره می‌گذارد (استخرش کم می‌شود).
            point: خانه‌ی مقصد.

        Returns:
            MillCheckResult: دوزهای تازه‌تشکیل‌شده بر اثر این قرارگیری.

        Raises:
            RulesViolation: طبق قوانین `validate_placement`.
        """
        Rules.validate_placement(board, player, point)
        player.place_from_reserve()
        board.place(point, player.color)
        return MillDetector.detect_new_mills(board, point, player.color)

    @staticmethod
    def legal_placement_points(board: Board, player: Player) -> tuple[int, ...]:
        """تمام خانه‌های خالی که `player` در حال حاضر می‌تواند در آن‌ها بگذارد."""
        if not player.has_reserve:
            return ()
        return board.empty_points()

    # ===========================================================
    # مرحله‌ی دوم — جابه‌جایی مهره (MOVE) — شامل حالت پرواز
    # ===========================================================

    @staticmethod
    def validate_movement(board: Board, player: Player, source: int, destination: int) -> None:
        """اعتبارسنجی این‌که جابه‌جایی از `source` به `destination` مجاز است.

        قانون همسایگی فقط وقتی اعمال می‌شود که بازیکن در حالت پرواز
        نباشد؛ در حالت پرواز، هر خانه‌ی خالی مقصد مجاز است.

        Raises:
            RulesViolation: اگر بازیکن هنوز در فاز PLACEMENT باشد، مبدأ
                متعلق به او نباشد، مقصد اشغال باشد، یا (در حالت
                غیرپرواز) مبدأ و مقصد همسایه نباشند.
        """
        if player.has_reserve:
            raise RulesViolation(
                f"بازیکن {player.color.value} هنوز مهره در استخر دارد و باید PLACE کند، نه MOVE."
            )
        if board.occupant_of(source) is not player.color:
            raise RulesViolation(f"خانه‌ی {source} متعلق به بازیکن {player.color.value} نیست.")
        if not board.is_empty(destination):
            raise RulesViolation(f"خانه‌ی {destination} خالی نیست.")
        if not player.is_flying(board) and not board.is_adjacent(source, destination):
            raise RulesViolation(
                f"خانه‌ی {destination} همسایه‌ی مستقیم {source} نیست و بازیکن در حالت پرواز نیست."
            )

    @staticmethod
    def apply_movement(board: Board, player: Player, source: int, destination: int) -> MillCheckResult:
        """جابه‌جایی مهره را پس از اعتبارسنجی اعمال می‌کند و نتیجه‌ی تشخیص دوز را برمی‌گرداند.

        Returns:
            MillCheckResult: دوزهای تازه‌تشکیل‌شده بر اثر این جابه‌جایی
                (فقط خطوط عبوری از `destination` بررسی می‌شوند).

        Raises:
            RulesViolation: طبق قوانین `validate_movement`.
        """
        Rules.validate_movement(board, player, source, destination)
        board.move_piece(source, destination)
        return MillDetector.detect_new_mills(board, destination, player.color)

    @staticmethod
    def legal_destinations(board: Board, player: Player, source: int) -> tuple[int, ...]:
        """خانه‌های مقصدِ مجاز برای جابه‌جایی مهره‌ی روی `source`.

        در حالت پرواز، تمام خانه‌های خالی صفحه؛ در غیر این صورت فقط
        همسایه‌های خالی.
        """
        if player.has_reserve or board.occupant_of(source) is not player.color:
            return ()
        if player.is_flying(board):
            return board.empty_points()
        return tuple(n for n in board.neighbors_of(source) if board.is_empty(n))

    # ===========================================================
    # حذف مهره (REMOVE) — اولویت استخر، سپس صفحه با محافظت دوز
    # ===========================================================

    @staticmethod
    def removable_board_points(board: Board, opponent: Player) -> tuple[int, ...]:
        """خانه‌های مجاز برای حذف از روی صفحه‌ی حریف.

        طبق قانون سفارشی این نسخه: با تشکیل دوز، هر مهره‌ی حریف روی
        صفحه قابل حذف است — حتی اگر آن مهره در حال حاضر داخل یک دوز
        کامل باشد. یعنی محافظت از مهره‌ی داخل دوز اعمال نمی‌شود.
        """
        return board.points_of(opponent.color)

    @staticmethod
    def removal_options(board: Board, opponent: Player) -> RemovalOptions:
        """گزینه‌های مجاز حذف را طبق اولویت «اول استخر، بعد صفحه» برمی‌گرداند.

        این متد باید بلافاصله پیش از هر حذف منفرد (حتی در یک توالی
        حذف چندگانه) دوباره فراخوانی شود، چون وضعیت استخر/صفحه‌ی
        حریف ممکن است بین دو حذف متوالی تغییر کرده باشد.
        """
        if opponent.has_reserve:
            return RemovalOptions(source=RemovalSource.RESERVE)
        return RemovalOptions(
            source=RemovalSource.BOARD,
            board_points=Rules.removable_board_points(board, opponent),
        )

    @staticmethod
    def apply_removal(board: Board, opponent: Player, chosen_point: int | None = None) -> Move:
        """یک حذف واحد را طبق گزینه‌های مجاز فعلی اعمال می‌کند.

        Args:
            board: صفحه‌ی بازی.
            opponent: بازیکنی که یکی از مهره‌هایش حذف می‌شود.
            chosen_point: فقط وقتی مبدأ حذف BOARD باشد لازم است؛
                باید یکی از مقادیر `removal_options(...).board_points`
                باشد. برای حذف از RESERVE باید None باشد.

        Returns:
            Move: نمایش این حذف (برای تاریخچه/لاگ در game.py).

        Raises:
            RulesViolation: اگر `chosen_point` با گزینه‌های مجاز فعلی
                سازگار نباشد.
        """
        options = Rules.removal_options(board, opponent)

        if options.source is RemovalSource.RESERVE:
            if chosen_point is not None:
                raise RulesViolation("برای حذف از استخر نباید خانه‌ای انتخاب شود.")
            opponent.remove_reserve_piece()
            return Move.remove_from_reserve(opponent.color)

        if chosen_point is None or chosen_point not in options.board_points:
            raise RulesViolation(
                f"خانه‌ی {chosen_point} برای حذف مجاز نیست. گزینه‌های مجاز: {options.board_points}"
            )
        board.remove(chosen_point)
        return Move.remove_from_board(chosen_point, opponent.color)

    @staticmethod
    def legal_removal_actions(board: Board, opponent: Player) -> tuple[Move, ...]:
        """تمام اقدام‌های REMOVE مجاز فعلی را به‌صورت Move برمی‌گرداند (هوک AI)."""
        options = Rules.removal_options(board, opponent)
        if options.source is RemovalSource.RESERVE:
            return (Move.remove_from_reserve(opponent.color),)
        return tuple(Move.remove_from_board(p, opponent.color) for p in options.board_points)

    # ===========================================================
    # فهرست کامل اقدام‌های مجاز (هوک اصلی AI — Minimax/Alpha-Beta)
    # ===========================================================

    @staticmethod
    def legal_actions(board: Board, player: Player) -> tuple[Move, ...]:
        """تمام اقدام‌های PLACE یا MOVE مجاز فعلی برای `player` را برمی‌گرداند.

        نوع اقدام بر اساس فاز شخصی همین بازیکن تعیین می‌شود (نه فاز
        سراسری بازی) — طبق طراحی per-player در player.py. این متد
        هیچ اقدام REMOVE برنمی‌گرداند؛ آن مسئولیت `legal_removal_actions`
        است، چون REMOVE فقط پس از تشکیل دوز و در حالت جداگانه رخ می‌دهد.
        """
        if player.phase is GamePhase.PLACEMENT:
            return tuple(Move.place(p, player.color) for p in Rules.legal_placement_points(board, player))

        actions: list[Move] = []
        for source in board.points_of(player.color):
            for destination in Rules.legal_destinations(board, player, source):
                actions.append(Move.move(source, destination, player.color))
        return tuple(actions)

    @staticmethod
    def has_legal_action(board: Board, player: Player) -> bool:
        """آیا `player` حداقل یک اقدام PLACE/MOVE مجاز دارد (برای تشخیص Stalemate)."""
        return len(Rules.legal_actions(board, player)) > 0

    # ===========================================================
    # شرایط پایان بازی
    # ===========================================================

    @staticmethod
    def winner_by_elimination(board: Board, white: Player, black: Player) -> PlayerColor | None:
        """اگر یکی از بازیکنان بر اثر کمبود مهره باخته باشد، رنگ برنده را برمی‌گرداند.

        باخت یعنی مجموع مهره‌های باقی‌مانده (استخر + صفحه) کمتر از
        حد نصاب مجاز است (طبق `Player.is_defeated`).

        Returns:
            PlayerColor | None: رنگ برنده، یا None اگر هیچ بازیکنی
                هنوز بر اثر کمبود مهره نباخته باشد.
        """
        if white.is_defeated(board):
            return PlayerColor.BLACK
        if black.is_defeated(board):
            return PlayerColor.WHITE
        return None

    @staticmethod
    def winner_by_stalemate(board: Board, player_to_move: Player) -> PlayerColor | None:
        """اگر `player_to_move` هیچ اقدام مجازی نداشته باشد، رنگ حریف (برنده) را برمی‌گرداند."""
        if Rules.has_legal_action(board, player_to_move):
            return None
        return player_to_move.color.opponent()

    @staticmethod
    def is_draw(moves_without_removal: int) -> bool:
        """آیا طبق شمارنده‌ی حرکات متوالیِ بدون حذف، بازی باید مساوی اعلام شود.

        این متد خالص است؛ شمارنده‌ی واقعی توسط game.py نگه‌داری و پس
        از هر نوبت کامل (با یا بدون حذف) به‌روزرسانی می‌شود.
        """
        return moves_without_removal >= DRAW_MOVE_LIMIT
