
#risk_manager.py


import redis
import logging

# =====================================================
# LOGGER
# =====================================================
log = logging.getLogger("risk_manager")
logging.basicConfig(level=logging.INFO)

# =====================================================
# REDIS
# =====================================================
r = redis.Redis(decode_responses=True)

# =====================================================
# RISK MANAGER
# =====================================================
class RiskManager:
    """
    Centralized risk controller.
    Shared across Strategy, Execution, Exit engines via Redis.
    """

    def __init__(
        self,
        capital: float,
        max_risk_per_trade: float = 0.01,   # 1% per trade
        max_daily_loss: float = 0.03        # 3% per day
    ):
        self.capital = capital
        self.max_risk_per_trade = max_risk_per_trade
        self.max_daily_loss = max_daily_loss

        # Initialize Redis keys if not present
        r.setnx("risk:daily_loss", 0)
        r.setnx("risk:trade_count", 0)
        r.setnx("risk:active", 1)

    # =================================================
    # CORE CHECKS
    # =================================================
    def can_trade(self) -> bool:
        """
        Global kill-switch check.
        """
        active = int(r.get("risk:active") or 1)
        if not active:
            log.warning("🛑 RISK BLOCK | risk:active=0")
            return False

        daily_loss = float(r.get("risk:daily_loss") or 0)
        allowed_loss = self.capital * self.max_daily_loss

        if daily_loss >= allowed_loss:
            log.warning(
                "🛑 DAILY LOSS LIMIT HIT | loss=%.2f allowed=%.2f",
                daily_loss,
                allowed_loss
            )
            return False

        return True

    # =================================================
    # POSITION SIZING
    # =================================================
    def position_size(self, entry_price: float, stop_loss: float) -> int:
        """
        Risk-based position sizing.
        """
        if entry_price <= 0 or stop_loss <= 0:
            return 0

        per_unit_risk = abs(entry_price - stop_loss)
        if per_unit_risk == 0:
            return 0

        risk_amount = self.capital * self.max_risk_per_trade
        qty = risk_amount / per_unit_risk

        return max(int(qty), 0)

    # =================================================
    # LOSS RECORDING (CALLED FROM EXECUTION ENGINE)
    # =================================================
    def record_loss(self, loss_amount: float):
        """
        Update daily loss after a losing trade.
        """
        if loss_amount <= 0:
            return

        current_loss = float(r.get("risk:daily_loss") or 0)
        new_loss = current_loss + loss_amount

        r.set("risk:daily_loss", new_loss)

        log.warning(
            "⚠️ LOSS RECORDED | +%.2f | daily_loss=%.2f",
            loss_amount,
            new_loss
        )

    # =================================================
    # TRADE COUNT (OPTIONAL, FUTURE USE)
    # =================================================
    def record_trade(self):
        count = int(r.get("risk:trade_count") or 0)
        r.set("risk:trade_count", count + 1)

    # =================================================
    # MANUAL CONTROLS
    # =================================================
    def disable_trading(self):
        r.set("risk:active", 0)
        log.critical("🛑 TRADING DISABLED MANUALLY")

    def enable_trading(self):
        r.set("risk:active", 1)
        log.info("🟢 TRADING ENABLED")

    # =================================================
    # RESET (CALLED BY DAILY RESET ENGINE)
    # =================================================
    def reset_daily(self):
        r.set("risk:daily_loss", 0)
        r.set("risk:trade_count", 0)
        r.set("risk:active", 1)

        log.info("🔄 DAILY RISK RESET COMPLETED")
