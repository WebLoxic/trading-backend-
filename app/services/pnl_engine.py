
#pnl_engine.py 

from decimal import Decimal
from sqlalchemy import text
from app.db import SessionLocal


def calculate_positions_with_pnl(user_id: int, redis_client):
    """
    Returns all open positions with LIVE PnL
    """
    db = SessionLocal()

    try:
        rows = db.execute(
            text("""
                SELECT
                    instrument_token,
                    symbol,
                    exchange,
                    quantity,
                    avg_price
                FROM positions
                WHERE user_id = :uid
                  AND status = 'OPEN'
            """),
            {"uid": user_id}
        ).fetchall()

        positions = []

        for r in rows:
            token, symbol, exchange, qty, avg_price = r

            ltp = redis_client.get(f"ltp:{token}")
            ltp = Decimal(ltp) if ltp else Decimal(avg_price)

            qty = Decimal(qty)
            avg_price = Decimal(avg_price)

            unrealized_pnl = (ltp - avg_price) * qty
            pnl_pct = (
                ((ltp - avg_price) / avg_price) * 100
                if avg_price > 0 else 0
            )

            positions.append({
                "instrument_token": token,
                "symbol": symbol,
                "exchange": exchange,
                "quantity": int(qty),
                "avg_price": float(avg_price),
                "ltp": float(ltp),
                "unrealized_pnl": float(unrealized_pnl),
                "pnl_percent": round(float(pnl_pct), 2)
            })

        return positions

    finally:
        db.close()
