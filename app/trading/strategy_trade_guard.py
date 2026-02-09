

#strategy_trade_guard.py

from sqlalchemy import text
from app.db import SessionLocal


def is_strategy_auto_enabled(user_id: int, strategy_key: str) -> bool:
    db = SessionLocal()
    try:
        row = db.execute(
            text("""
                SELECT auto_trade FROM strategy_settings
                WHERE user_id=:u AND strategy_key=:k
            """),
            {"u": user_id, "k": strategy_key}
        ).first()

        return row and row.auto_trade is True
    finally:
        db.close()
