
#app/services/orders_sync.py

import asyncio
import logging
from datetime import datetime

log = logging.getLogger("orders_sync")


class OrdersSyncService:
    def __init__(self, kite, broadcaster):
        self.kite = kite
        self.broadcaster = broadcaster
        self.last_status = {}

    # ================= SNAPSHOT =================
    async def send_snapshot(self, user_id: int):
        orders = self.kite.orders()

        snapshot = []
        for o in orders:
            oid = o["order_id"]
            self.last_status[oid] = o["status"]

            snapshot.append({
                "order_id": oid,
                "symbol": o["tradingsymbol"],
                "exchange": o["exchange"],
                "side": o["transaction_type"],
                "quantity": o["quantity"],
                "filled_qty": o["filled_quantity"],
                "avg_price": o["average_price"],
                "status": o["status"],
                "order_type": o["order_type"],
                "product": o["product"],
                "timestamp": o["order_timestamp"],
            })

        await self.broadcaster.broadcast(
            user_id,
            {
                "type": "orders_snapshot",
                "orders": snapshot
            }
        )

        log.info(f"📦 Orders snapshot sent | user={user_id} | count={len(snapshot)}")

    # ================= REALTIME =================
class OrdersSyncService:
    def __init__(self, kite, broadcaster):
        self.kite = kite
        self.broadcaster = broadcaster
        self.last_status = {}

    async def send_snapshot(self, user_id: int):
        orders = self.kite.orders()
        snapshot = []

        for o in orders:
            snapshot.append({
                "order_id": o["order_id"],
                "symbol": o["tradingsymbol"],
                "status": o["status"],
                "qty": o["quantity"],
                "filled": o["filled_quantity"],
                "price": o["average_price"]
            })
            self.last_status[o["order_id"]] = o["status"]

        await self.broadcaster.send(
            user_id,
            {"type": "orders_snapshot", "orders": snapshot}
        )

    async def poll_orders(self, user_id: int):
        while True:
            orders = self.kite.orders()

            for o in orders:
                oid = o["order_id"]
                status = o["status"]

                if self.last_status.get(oid) != status:
                    self.last_status[oid] = status
                    await self.broadcaster.send(
                        user_id,
                        {
                            "type": "order_update",
                            "order_id": oid,
                            "symbol": o["tradingsymbol"],
                            "status": status,
                            "qty": o["quantity"],
                            "filled": o["filled_quantity"],
                            "price": o["average_price"]
                        }
                    )

            await asyncio.sleep(1)
