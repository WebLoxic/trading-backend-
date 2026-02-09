

#trade_env_guard.py

from sqlalchemy import text
from app.db import SessionLocal


def get_trade_env(user_id: int) -> str:
    db = SessionLocal()
    try:
        row = db.execute(
            text("""
                SELECT trade_env FROM user_settings WHERE user_id=:u
            """),
            {"u": user_id}
        ).first()

        return row.trade_env if row else "PAPER"
    finally:
        db.close()
