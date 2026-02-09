
#positions_sync.py 

import asyncio
import logging

log = logging.getLogger("positions_sync")


class PositionsSyncService:
    def __init__(self, kite, broadcaster):
        self.kite = kite
        self.broadcaster = broadcaster
        self.last_pnl = {}

    async def send_snapshot(self, user_id: int):
        positions = self.kite.positions()["net"]

        snapshot = []
        for p in positions:
            key = f"{p['tradingsymbol']}_{p['product']}"
            self.last_pnl[key] = p["pnl"]

            snapshot.append({
                "symbol": p["tradingsymbol"],
                "exchange": p["exchange"],
                "quantity": p["quantity"],
                "avg_price": p["average_price"],
                "ltp": p["last_price"],
                "pnl": p["pnl"],
                "day_pnl": p["day_pnl"],
                "product": p["product"],
            })

        await self.broadcaster.broadcast(
            user_id,
            {"type": "positions_snapshot", "positions": snapshot}
        )

        log.info(f"📦 Positions snapshot sent | user={user_id} | count={len(snapshot)}")

    async def poll_positions(self, user_id: int):
        while True:
            try:
                positions = self.kite.positions()["net"]

                for p in positions:
                    key = f"{p['tradingsymbol']}_{p['product']}"
                    pnl = p["pnl"]

                    if self.last_pnl.get(key) != pnl:
                        self.last_pnl[key] = pnl

                        await self.broadcaster.broadcast(
                            user_id,
                            {
                                "type": "position_update",
                                "symbol": p["tradingsymbol"],
                                "quantity": p["quantity"],
                                "avg_price": p["average_price"],
                                "ltp": p["last_price"],
                                "pnl": pnl,
                                "day_pnl": p["day_pnl"],
                            }
                        )

            except Exception:
                log.exception("❌ Positions sync error")

            await asyncio.sleep(2)
