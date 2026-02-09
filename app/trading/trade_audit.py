
#trade_audit.py

from sqlalchemy import text
from app.db import SessionLocal


def log_trade(
    user_id: int,
    token: int,
    signal: str,
    mode: str,
    order_id: str = None,
    status: str = "EXECUTED",
    price: float = None
):
    db = SessionLocal()
    try:
        db.execute(
            text("""
                INSERT INTO trade_audit_logs
                (user_id, token, signal, mode, order_id, status, price)
                VALUES (:u, :t, :s, :m, :o, :st, :p)
            """),
            {
                "u": user_id,
                "t": token,
                "s": signal,
                "m": mode,
                "o": order_id,
                "st": status,
                "p": price
            }
        )
        db.commit()
    finally:
        db.close()
