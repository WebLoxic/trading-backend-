
#positions_pushers.py 

import asyncio
from app.ws.positions_ws_routes import position_broadcaster
from app.services.zerodha_account_service import ZerodhaAccountService


class PositionsPusher:

    def __init__(self, loop):
        self.loop = loop

    def push(self, user_id: int):
        service = ZerodhaAccountService(user_id)
        positions = service.get_positions()

        asyncio.run_coroutine_threadsafe(
            position_broadcaster.broadcast_to_user(
                user_id,
                {
                    "type": "positions",
                    "data": positions
                }
            ),
            self.loop
        )
