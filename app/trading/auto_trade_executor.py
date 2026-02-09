

#auto_trade_executor.py


import logging
from app.kite_client import kite_client
from app.risk.risk_guard import risk_guard

log = logging.getLogger("auto.trade")


class AutoTradeExecutor:

    def __init__(self, user_id: int):
        self.user_id = user_id
        self.kite = kite_client.get_user_kite(user_id)

    def execute(self, payload: dict):
        signal = payload["signal"]
        token = payload["meta"]["token"]
        ltp = payload["ltp"]
        stoploss = payload["stoploss"]
        strategy = payload["strategy"]

        # 🔥 POSITION SIZING
        max_risk = payload.get("max_trade_loss", 1000)
        sl_dist = abs(ltp - stoploss)
        qty = max(1, int(max_risk / sl_dist))

        # 🛡️ RISK CHECK
        if not risk_guard.can_place_trade(
            self.user_id, ltp, stoploss, qty
        ):
            log.warning("🚫 Trade blocked by Risk Engine")
            return

        # 🚀 ORDER
        if signal == "BUY":
            self.kite.place_order(
                variety=self.kite.VARIETY_REGULAR,
                exchange=self.kite.EXCHANGE_NSE,
                tradingsymbol=payload["symbol"],
                transaction_type=self.kite.TRANSACTION_TYPE_BUY,
                quantity=qty,
                order_type=self.kite.ORDER_TYPE_MARKET,
                product=self.kite.PRODUCT_MIS
            )

        elif signal == "SELL":
            self.kite.place_order(
                variety=self.kite.VARIETY_REGULAR,
                exchange=self.kite.EXCHANGE_NSE,
                tradingsymbol=payload["symbol"],
                transaction_type=self.kite.TRANSACTION_TYPE_SELL,
                quantity=qty,
                order_type=self.kite.ORDER_TYPE_MARKET,
                product=self.kite.PRODUCT_MIS
            )
