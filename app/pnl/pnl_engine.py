
#pnl_engine.py

from sqlalchemy import text
from app.db import SessionLocal


def update_unrealized_pnl(user_id: int, token: int, ltp: float):
    db = SessionLocal()
    try:
        row = db.execute(
            text("""
                SELECT qty, avg_price
                FROM positions_live
                WHERE user_id=:u AND token=:t
            """),
            {"u": user_id, "t": token}
        ).first()

        if not row:
            return

        pnl = (ltp - row.avg_price) * row.qty

        db.execute(
            text("""
                UPDATE positions_live
                SET ltp=:l, unrealized_pnl=:p, updated_at=now()
                WHERE user_id=:u AND token=:t
            """),
            {"l": ltp, "p": pnl, "u": user_id, "t": token}
        )
        db.commit()
    finally:
        db.close()
