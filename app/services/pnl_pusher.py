
#pnl_pusher.py 

import asyncio
from decimal import Decimal
from sqlalchemy import text
from app.db import SessionLocal

class LivePnLPusher:
    def __init__(self, broadcaster, redis, loop):
        self.broadcaster = broadcaster
        self.redis = redis
        self.loop = loop

    def on_tick(self, instrument_token: int):
        users = self.redis.smembers(f"token_users:{instrument_token}")
        if not users:
            return

        for uid in users:
            asyncio.run_coroutine_threadsafe(
                self.push_user_pnl(int(uid)),
                self.loop
            )

    async def push_user_pnl(self, user_id: int):
        db = SessionLocal()
        try:
            rows = db.execute(
                text("""
                    SELECT instrument_token, net_qty, avg_price, symbol
                    FROM positions
                    WHERE user_id = :uid AND status = 'OPEN'
                """),
                {"uid": user_id}
            ).mappings().all()

            pnl_data = []
            total_pnl = Decimal(0)

            for r in rows:
                ltp = self.redis.get(f"ltp:{r['instrument_token']}")
                if not ltp:
                    continue

                ltp = Decimal(ltp)
                pnl = (ltp - r["avg_price"]) * r["net_qty"]
                total_pnl += pnl

                pnl_data.append({
                    "token": r["instrument_token"],
                    "symbol": r["symbol"],
                    "qty": float(r["net_qty"]),
                    "avg_price": float(r["avg_price"]),
                    "ltp": float(ltp),
                    "pnl": float(pnl)
                })

            await self.broadcaster.broadcast_to_user(
                user_id,
                {
                    "type": "pnl",
                    "total_pnl": float(total_pnl),
                    "positions": pnl_data
                }
            )

        finally:
            db.close()
