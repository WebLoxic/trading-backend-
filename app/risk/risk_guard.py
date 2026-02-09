

#risk_guard.py

from sqlalchemy import text
from app.db import SessionLocal


class RiskGuard:

    def can_place_trade(
        self,
        user_id: int,
        entry: float,
        stoploss: float,
        qty: int
    ) -> bool:

        db = SessionLocal()
        try:
            risk = db.execute(
                text("""
                    SELECT max_trade_loss,
                           max_daily_loss,
                           max_trades_per_day,
                           max_open_positions
                    FROM risk_settings
                    WHERE user_id=:u
                """),
                {"u": user_id}
            ).first()

            if not risk:
                return False

            # 1️⃣ Per-trade SL risk
            trade_risk = abs(entry - stoploss) * qty
            if trade_risk > risk.max_trade_loss:
                return False

            # 2️⃣ Daily loss
            daily_pnl = db.execute(
                text("""
                    SELECT COALESCE(SUM(pnl), 0)
                    FROM trade_audit_logs
                    WHERE user_id=:u
                    AND created_at::date = CURRENT_DATE
                """),
                {"u": user_id}
            ).scalar()

            if abs(daily_pnl) >= risk.max_daily_loss:
                return False

            # 3️⃣ Trades/day
            trades_today = db.execute(
                text("""
                    SELECT COUNT(*)
                    FROM trade_audit_logs
                    WHERE user_id=:u
                    AND created_at::date = CURRENT_DATE
                """),
                {"u": user_id}
            ).scalar()

            if trades_today >= risk.max_trades_per_day:
                return False

            # 4️⃣ Open positions
            open_pos = db.execute(
                text("""
                    SELECT COUNT(*)
                    FROM positions_live
                    WHERE user_id=:u
                """),
                {"u": user_id}
            ).scalar()

            if open_pos >= risk.max_open_positions:
                return False

            return True

        finally:
            db.close()


risk_guard = RiskGuard()
