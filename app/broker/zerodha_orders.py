from kiteconnect import KiteConnect
from sqlalchemy import text
from app.db import SessionLocal
from app.settings import KITE_API_KEY

def sync_zerodha_orders(user_id: int):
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
            return

        kite = KiteConnect(api_key=KITE_API_KEY)
        kite.set_access_token(token)

        orders = kite.orders()

        for o in orders:
            db.execute(
                text("""
                    INSERT INTO order_executions (
                        user_id, broker_order_id, symbol, exchange,
                        side, quantity, average_price,
                        status, reject_reason, created_at
                    )
                    VALUES (
                        :uid, :oid, :symbol, :ex,
                        :side, :qty, :price,
                        :status, :reason, NOW()
                    )
                    ON CONFLICT (broker_order_id)
                    DO UPDATE SET
                        status = EXCLUDED.status,
                        average_price = EXCLUDED.average_price,
                        reject_reason = EXCLUDED.reject_reason
                """),
                {
                    "uid": user_id,
                    "oid": o["order_id"],
                    "symbol": o["tradingsymbol"],
                    "ex": o["exchange"],
                    "side": o["transaction_type"],
                    "qty": o["quantity"],
                    "price": o["average_price"] or 0,
                    "status": o["status"],
                    "reason": o.get("status_message"),
                }
            )

        db.commit()
    finally:
        db.close()
