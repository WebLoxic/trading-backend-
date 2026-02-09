
#paper_executor.py

from decimal import Decimal
from sqlalchemy import text
from app.db import SessionLocal
import logging
from datetime import datetime

log = logging.getLogger("paper_executor")

def place_order(
    *,
    user_id: int,
    instrument_token: int,
    symbol: str,
    exchange: str,
    side: str,
    quantity: int,
    price: Decimal,
):
    db = SessionLocal()
    try:
        log.info(
            f"🟡 PAPER ORDER | {side} | {symbol} | QTY {quantity} @ {price}"
        )

        # ✅ FAKE BROKER ORDER ID
        order_id = f"PAPER-{int(datetime.utcnow().timestamp())}"

        # ✅ ALWAYS SUCCESS
        return {
            "order_id": order_id,
            "status": "SUCCESS",
            "filled_price": Decimal(price),
            "exchange_time": datetime.utcnow(),
        }

    except Exception as e:
        log.exception("❌ PAPER ORDER FAILED")
        raise

    finally:
        db.close()
