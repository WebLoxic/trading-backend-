
#funds_sync.py 

import asyncio
import logging

log = logging.getLogger("funds_sync")


class FundsSyncService:
    def __init__(self, kite, broadcaster):
        self.kite = kite
        self.broadcaster = broadcaster
        self.last_net = None

    async def send_snapshot(self, user_id: int):
        equity = self.kite.margins()["equity"]

        payload = {
            "type": "funds_snapshot",
            "available": equity["available"]["cash"],
            "used": equity["utilised"]["debits"],
            "net": equity["net"],
            "exposure": equity["utilised"]["exposure"],
        }

        self.last_net = equity["net"]

        await self.broadcaster.broadcast(user_id, payload)
        log.info(f"📦 Funds snapshot sent | user={user_id}")

    async def poll_funds(self, user_id: int):
        while True:
            try:
                equity = self.kite.margins()["equity"]
                net = equity["net"]

                if net != self.last_net:
                    self.last_net = net

                    await self.broadcaster.broadcast(
                        user_id,
                        {
                            "type": "funds_update",
                            "available": equity["available"]["cash"],
                            "used": equity["utilised"]["debits"],
                            "net": net,
                            "exposure": equity["utilised"]["exposure"],
                        }
                    )

            except Exception:
                log.exception("❌ Funds sync error")

            await asyncio.sleep(5)
