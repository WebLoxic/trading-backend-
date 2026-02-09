
#zerodha_executor.py 

import logging
from decimal import Decimal

from kiteconnect import KiteConnect
from kiteconnect.exceptions import KiteException

from sqlalchemy import text
from app.db import SessionLocal
from app.settings import KITE_API_KEY

log = logging.getLogger("zerodha_executor")


# =====================================================
# 🔐 Get latest active Zerodha access token for user
# =====================================================
def get_user_access_token(user_id: int) -> str:
    db = SessionLocal()
    try:
        token = db.execute(
            text("""
                SELECT access_token
                FROM zerodha_broker_token
                WHERE user_id = :uid
                ORDER BY login_time DESC
                LIMIT 1
            """),
            {"uid": user_id}
        ).scalar()

        if not token:
            raise Exception("Zerodha not connected for this user")

        return token
    finally:
        db.close()


# =====================================================
# 🚀 PLACE REAL ORDER ON ZERODHA
# =====================================================
def place_order(
    user_id: int,
    instrument_token: int,
    symbol: str,
    exchange: str,
    side: str,            # BUY / SELL
    quantity: int,
    price: Decimal,
):
    """
    Returns:
    --------
    On success:
        {
            "status": "COMPLETE",
            "order_id": "<zerodha_order_id>",
            "filled_price": float
        }

    On rejection:
        {
            "status": "REJECTED",
            "reason": "<exact zerodha reason>"
        }
    """

    try:
        # 🔐 Access token from DB
        access_token = get_user_access_token(user_id)

        # 🔌 Kite client
        kite = KiteConnect(api_key=KITE_API_KEY)
        kite.set_access_token(access_token)

        # 🟢 Place MARKET order
        order_id = kite.place_order(
            variety=kite.VARIETY_REGULAR,
            exchange=exchange,
            tradingsymbol=symbol,
            transaction_type=side,           # BUY / SELL
            quantity=quantity,
            order_type=kite.ORDER_TYPE_MARKET,
            product=kite.PRODUCT_CNC          # change to MIS if needed
        )

        log.info(
            "🟢 ZERODHA ORDER PLACED | user=%s | %s %s | order_id=%s",
            user_id, side, symbol, order_id
        )

        return {
            "status": "COMPLETE",
            "order_id": order_id,
            "filled_price": float(price),
        }

    except KiteException as e:
        # 🔴 EXACT ZERODHA REJECTION (margin, RMS, product, etc.)
        log.warning(
            "🔴 ZERODHA ORDER REJECTED | user=%s | %s %s | reason=%s",
            user_id, side, symbol, str(e)
        )
        return {
            "status": "REJECTED",
            "reason": str(e),
        }

    except Exception as e:
        # 🔥 Any unexpected error
        log.exception("🔥 ZERODHA ORDER ERROR")
        return {
            "status": "REJECTED",
            "reason": "Broker error: " + str(e),
        }



# =====================================================
# 🔌 GET AUTHENTICATED KITE CLIENT (FOR ORDER SYNC, HISTORY)
# =====================================================
def get_kite(user_id: int) -> KiteConnect:
    """
    Returns authenticated KiteConnect instance
    Used by:
    - order_sync
    - order history
    - funds / positions sync
    """

    access_token = get_user_access_token(user_id)

    kite = KiteConnect(api_key=KITE_API_KEY)
    kite.set_access_token(access_token)

    return kite
