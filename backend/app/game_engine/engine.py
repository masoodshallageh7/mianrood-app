# -----------------------------
# engine.py — موتور State Machine بازی
#
# Engine هیچ قانونی نمی‌شناسد؛ فقط می‌داند «الان در کدام حالت هستیم»
# و «با دریافت کدام اقدام، به کدام حالت بعدی برویم». تمام تصمیم‌های
# قانونی (آیا این اقدام مجاز است؟ آیا دوزی تشکیل شد؟ آیا بازی تمام
# شد؟) به‌طور کامل به rules.py واگذار شده است. این جداسازی یعنی
# تغییر یک قانون بازی هرگز engine.py را دست نمی‌زند (Open/Closed).
#
# نکته‌ی طراحی — چرا فاز per-player روی State Machine اثر می‌گذارد:
#   چون phase در player.py «شخصی» است (نه سراسری)، حالت PLACE/MOVE
#   در ابتدای هر نوبت به‌صورت پویا از روی phase همان بازیکن تعیین
#   می‌شود، نه یک پرچم سراسری که فقط یک‌بار در کل بازی عوض شود.
#
# نکته‌ی طراحی — چرا CHECK_MILL و CHECK_WIN «گذرا» (Transient) هستند:
#   این دو حالت هیچ ورودی بیرونی نمی‌گیرند؛ صرفاً نقاط تصمیم داخلی
#   هستند که Engine بلافاصله و به‌صورت synchronous از آن‌ها عبور
#   می‌کند. آن‌ها را همچنان به‌صراحت روی self._state می‌نشانیم (برای
#   لاگ/دیباگ و وفاداری به طراحی اولیه‌ی State Machine)، اما تنها
#   حالت‌هایی که واقعاً منتظر اقدام بیرونی می‌مانند PLACE، MOVE،
#   REMOVE و GAME_OVER هستند.
# -----------------------------

from __future__ import annotations

from .board import Board
from .constants import GamePhase, GameResult, GameState, PlayerColor
from .mill_detector import MillCheckResult
from .move import Move
from .player import Player
from .rules import Rules


class EngineError(Exception):
    """خطای فراخوانی نامعتبر State Machine (اقدام در حالت نامناسب).

    این خطا مستقل از RulesViolation است: RulesViolation یعنی خودِ
    اقدام طبق قوانین بازی نامعتبر است؛ EngineError یعنی الان اصلاً
    زمان مناسبی برای این نوع اقدام نیست (مثلاً تلاش برای REMOVE
    وقتی حالت فعلی PLACE است).
    """


class Engine:
    """State Machine موتور بازی «دوز ۱۲ مهره‌ای».

    این کلاس وضعیت کامل یک نشست بازی در حال اجرا را نگه می‌دارد:
    صفحه، دو بازیکن، نوبت جاری، حالت فعلی، شمارنده‌ی حذف‌های معلق
    (برای دوز چندگانه) و شمارنده‌ی تساوی (حرکات متوالی بدون حذف).

    نمونه‌سازی تصادفیِ «بازیکن شروع‌کننده» عمداً اینجا نیست: Engine
    یک `first_player` مشخص می‌گیرد (تزریق وابستگی) تا کاملاً
    deterministic و قابل‌تست بماند؛ انتخاب تصادفی وظیفه‌ی game.py
    (لایه‌ی بالاتر، Facade) است.
    """

    def __init__(self, first_player: PlayerColor) -> None:
        """یک نشست جدید بازی می‌سازد و بلافاصله آماده‌ی دریافت اولین اقدام است.

        Args:
            first_player: رنگ بازیکنی که نوبت اول را دارد.
        """
        self.board: Board = Board()
        self.white: Player = Player(PlayerColor.WHITE)
        self.black: Player = Player(PlayerColor.BLACK)

        self._current_color: PlayerColor = first_player
        self._pending_removals: int = 0
        self._moves_without_removal: int = 0
        self._result: GameResult = GameResult.IN_PROGRESS
        self._state: GameState = self._expected_action_state(self.current_player)

    # ---------------------------------------------------------
    # پرس‌وجوهای عمومی (Read-only)
    # ---------------------------------------------------------

    @property
    def state(self) -> GameState:
        """حالت فعلی State Machine."""
        return self._state

    @property
    def result(self) -> GameResult:
        """نتیجه‌ی بازی؛ تا وقتی GAME_OVER نشده، IN_PROGRESS است."""
        return self._result

    @property
    def current_color(self) -> PlayerColor:
        """رنگ بازیکنی که نوبت اوست."""
        return self._current_color

    @property
    def current_player(self) -> Player:
        """شیء Player بازیکنی که نوبت اوست."""
        return self.white if self._current_color is PlayerColor.WHITE else self.black

    @property
    def opponent_player(self) -> Player:
        """شیء Player حریفِ بازیکن جاری.

        در حالت REMOVE، این همان بازیکنی است که مهره‌اش حذف می‌شود.
        """
        return self.black if self._current_color is PlayerColor.WHITE else self.white

    @property
    def pending_removals(self) -> int:
        """تعداد حذف‌های باقی‌مانده در توالی حذف فعلی (۰ اگر در حالت REMOVE نباشیم)."""
        return self._pending_removals

    @property
    def moves_without_removal(self) -> int:
        """شمارنده‌ی حرکات متوالی بدون حذف مهره (برای قانون تساوی)."""
        return self._moves_without_removal

    @property
    def is_game_over(self) -> bool:
        """آیا بازی به پایان رسیده است."""
        return self._state is GameState.GAME_OVER

    def legal_actions(self) -> tuple[Move, ...]:
        """اقدام‌های مجاز فعلی را برمی‌گرداند — هوک اصلی AI.

        بسته به `state` فعلی، یا اقدام‌های PLACE/MOVE بازیکن جاری را
        برمی‌گرداند، یا (در حالت REMOVE) اقدام‌های REMOVE مجاز روی
        حریف را. در GAME_OVER همیشه تاپل خالی است.
        """
        if self._state is GameState.REMOVE:
            return Rules.legal_removal_actions(self.board, self.opponent_player)
        if self._state in (GameState.PLACE, GameState.MOVE):
            return Rules.legal_actions(self.board, self.current_player)
        return ()

    # ---------------------------------------------------------
    # ورودی‌های بیرونی (Submit) — تنها راه تغییر وضعیت Engine
    # ---------------------------------------------------------

    def submit_placement(self, point: int) -> MillCheckResult:
        """قرار دادن مهره در `point` را برای بازیکن جاری ثبت می‌کند.

        فقط وقتی `state` برابر PLACE باشد مجاز است.

        Returns:
            MillCheckResult: دوزهای تازه‌تشکیل‌شده بر اثر این اقدام.

        Raises:
            EngineError: اگر حالت فعلی PLACE نباشد یا بازی تمام شده باشد.
            RulesViolation: اگر خود اقدام طبق قوانین بازی نامعتبر باشد.
        """
        self._require_state(GameState.PLACE)
        result = Rules.apply_placement(self.board, self.current_player, point)
        self._after_primary_action(result)
        return result

    def submit_movement(self, source: int, destination: int) -> MillCheckResult:
        """جابه‌جایی مهره از `source` به `destination` را برای بازیکن جاری ثبت می‌کند.

        فقط وقتی `state` برابر MOVE باشد مجاز است.

        Returns:
            MillCheckResult: دوزهای تازه‌تشکیل‌شده بر اثر این اقدام.

        Raises:
            EngineError: اگر حالت فعلی MOVE نباشد یا بازی تمام شده باشد.
            RulesViolation: اگر خود اقدام طبق قوانین بازی نامعتبر باشد.
        """
        self._require_state(GameState.MOVE)
        result = Rules.apply_movement(self.board, self.current_player, source, destination)
        self._after_primary_action(result)
        return result

    def submit_removal(self, chosen_point: int | None = None) -> Move:
        """یک حذف واحد از حریف را (طبق اولویت استخر/صفحه‌ی فعلی) ثبت می‌کند.

        فقط وقتی `state` برابر REMOVE باشد مجاز است. اگر دوز چندگانه
        تشکیل شده باشد، باید این متد به تعداد `pending_removals` بار
        پیاپی فراخوانی شود؛ گزینه‌های مجاز هر بار از نو محاسبه می‌شوند
        (به همین دلیل قبل از هر فراخوانی، از `Rules.removal_options`
        یا `legal_actions()` برای گرفتن گزینه‌های لحظه‌ای استفاده کنید).

        Args:
            chosen_point: شماره‌خانه‌ی مهره‌ی حذف‌شونده (فقط اگر مبدأ
                حذف صفحه باشد)؛ برای حذف از استخر باید None باشد.

        Returns:
            Move: نمایش این حذف (برای تاریخچه/لاگ).

        Raises:
            EngineError: اگر حالت فعلی REMOVE نباشد یا بازی تمام شده باشد.
            RulesViolation: اگر `chosen_point` با گزینه‌های مجاز فعلی سازگار نباشد.
        """
        self._require_state(GameState.REMOVE)
        move = Rules.apply_removal(self.board, self.opponent_player, chosen_point)
        self._pending_removals -= 1

        if self._pending_removals > 0:
            self._state = GameState.REMOVE  # هنوز توالی حذف ادامه دارد
        else:
            self._moves_without_removal = 0  # حذف رخ داد -> شمارنده‌ی تساوی صفر می‌شود
            self._advance_after_turn()

        return move

    # ---------------------------------------------------------
    # منطق داخلی State Machine
    # ---------------------------------------------------------

    def _expected_action_state(self, player: Player) -> GameState:
        """حالت مورد انتظار بعدی (PLACE یا MOVE) را طبق فاز شخصیِ `player` تعیین می‌کند."""
        return GameState.PLACE if player.phase is GamePhase.PLACEMENT else GameState.MOVE

    def _require_state(self, expected: GameState) -> None:
        """تضمین می‌کند Engine در حالت مورد انتظار است، وگرنه EngineError می‌دهد."""
        if self.is_game_over:
            raise EngineError("بازی قبلاً تمام شده است؛ هیچ اقدام دیگری پذیرفته نمی‌شود.")
        if self._state is not expected:
            raise EngineError(
                f"اقدام درخواستی در حالت {expected.name} معتبر است، اما حالت فعلی {self._state.name} است."
            )

    def _after_primary_action(self, mill_result: MillCheckResult) -> None:
        """پس از یک PLACE یا MOVE موفق، مسیر CHECK_MILL را طی می‌کند.

        اگر دوز جدید تشکیل شده باشد وارد REMOVE می‌شویم (منتظر اقدام
        بیرونی)؛ وگرنه شمارنده‌ی تساوی افزایش می‌یابد و مستقیم به
        مرحله‌ی بعدی نوبت (CHECK_WIN و پس از آن نوبت بعدی) می‌رویم.
        """
        self._state = GameState.CHECK_MILL  # حالت گذرا؛ صرفاً برای وفاداری به طراحی FSM

        if mill_result.formed_any:
            self._pending_removals = mill_result.removable_piece_count
            self._state = GameState.REMOVE
        else:
            self._moves_without_removal += 1
            self._advance_after_turn()

    def _advance_after_turn(self) -> None:
        """پس از پایان کامل یک نوبت (با یا بدون حذف)، بررسی پایان بازی و رفتن به نوبت بعد.

        ترتیب بررسی:
            ۱. حذف بر اثر کمبود مهره (برای هر دو بازیکن).
            ۲. تساوی بر اثر شمارنده‌ی حرکات بدون حذف.
            ۳. تعویض نوبت به حریف.
            ۴. Stalemate برای بازیکنی که نوبتش تازه شروع شده.
            ۵. تعیین حالت بعدی (PLACE یا MOVE) طبق فاز شخصی بازیکن جدید.

        نکته‌ی درستی (Invariant) درباره‌ی حذف چندگانه: چون حداکثر
        تعداد دوز هم‌زمانِ عبوری از یک خانه برابر ۳ است (بیشترین
        درجه‌ی یک نقطه در گراف mills) و حداقل مهره‌ی لازم برای زنده
        ماندن یک بازیکن هم دقیقاً ۳ است (FLYING_THRESHOLD)، هرگز در
        وسط یک توالی حذف چندگانه به کمبود مهره برای انتخاب برنمی‌خوریم؛
        بررسی باخت عمداً فقط یک‌بار پس از پایان کامل توالی حذف انجام
        می‌شود، نه پس از هر حذف منفرد.
        """
        self._state = GameState.CHECK_WIN  # حالت گذرا

        elimination_winner = Rules.winner_by_elimination(self.board, self.white, self.black)
        if elimination_winner is not None:
            self._finish_game(
                GameResult.WHITE_WINS if elimination_winner is PlayerColor.WHITE else GameResult.BLACK_WINS
            )
            return

        if Rules.is_draw(self._moves_without_removal):
            self._finish_game(GameResult.DRAW)
            return

        self._current_color = self._current_color.opponent()

        stalemate_winner = Rules.winner_by_stalemate(self.board, self.current_player)
        if stalemate_winner is not None:
            self._finish_game(
                GameResult.WHITE_WINS if stalemate_winner is PlayerColor.WHITE else GameResult.BLACK_WINS
            )
            return

        self._state = self._expected_action_state(self.current_player)

    def _finish_game(self, result: GameResult) -> None:
        """نتیجه‌ی نهایی را ثبت کرده و وارد حالت GAME_OVER می‌شود."""
        self._result = result
        self._state = GameState.GAME_OVER

    def __repr__(self) -> str:
        return (
            f"Engine(state={self._state.name}, turn={self._current_color.value}, "
            f"pending_removals={self._pending_removals}, result={self._result.name})"
        )
