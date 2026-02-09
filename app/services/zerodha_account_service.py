
#zerodha_account_service.py 

from kiteconnect import KiteConnect
from sqlalchemy import text
from app.db import SessionLocal
from app.settings import ZERODHA_API_KEY


class ZerodhaAccountService:

    def __init__(self, user_id: int):
        self.user_id = user_id
        self.kite = self._get_kite()

    def _get_kite(self) -> KiteConnect:
        db = SessionLocal()
        try:
            token = db.execute(
                text("""
                    SELECT access_token
                    FROM zerodha_broker_tokens
                    WHERE user_id = :uid
                      AND is_active = true
                    ORDER BY generated_at DESC
                    LIMIT 1
                """),
                {"uid": self.user_id}
            ).scalar()

            if not token:
                raise RuntimeError("No Zerodha token")

            kite = KiteConnect(api_key=ZERODHA_API_KEY)
            kite.set_access_token(token)
            return kite
        finally:
            db.close()

    # 🔹 FUNDS / MARGIN
    def get_funds(self):
        return self.kite.margins()["equity"]

    # 🔹 POSITIONS
    def get_positions(self):
        return self.kite.positions()["net"]

    # 🔹 ORDERS
    def get_orders(self):
        return self.kite.orders()

    # 🔹 PROFILE
    def get_profile(self):
        return self.kite.profile()
