import asyncio
import logging

log = logging.getLogger("zerodha_order_ws")


class ZerodhaOrderWS:
    def __init__(self, ticker, broadcaster, loop):
        self.ticker = ticker
        self.broadcaster = broadcaster
        self.loop = loop

        self.ticker.on_order_update = self.on_order_update

    def on_order_update(self, ws, order):
        """
        Zerodha sends full order dict here
        """
        try:
            user_id = int(order.get("user_id", 0))  # map properly if multi-user

            payload = {
                "type": "ORDER_UPDATE",
                "data": {
                    "order_id": order.get("order_id"),
                    "symbol": order.get("tradingsymbol"),
                    "exchange": order.get("exchange"),
                    "side": order.get("transaction_type"),
                    "status": order.get("status"),
                    "quantity": order.get("quantity"),
                    "filled_qty": order.get("filled_quantity"),
                    "avg_price": order.get("average_price"),
                    "price": order.get("price"),
                    "order_type": order.get("order_type"),
                    "product": order.get("product"),
                    "exchange_time": str(order.get("exchange_timestamp")),
                }
            }

            asyncio.run_coroutine_threadsafe(
                self.broadcaster.broadcast(user_id, payload),
                self.loop
            )

        except Exception as e:
            log.exception("❌ Order WS processing error", exc_info=e)
