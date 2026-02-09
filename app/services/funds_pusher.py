
#funds_pushers.py 

import asyncio
from app.ws.funds_ws_routes import funds_broadcaster
from app.services.zerodha_account_service import ZerodhaAccountService


class FundsPusher:

    def __init__(self, loop):
        self.loop = loop

    def push(self, user_id: int):
        service = ZerodhaAccountService(user_id)
        funds = service.get_funds()

        payload = {
            "type": "funds",
            "available_margin": funds["available"]["cash"],
            "used_margin": funds["utilised"]["debits"],
            "total_margin": funds["available"]["cash"] + funds["utilised"]["debits"],
            "opening_balance": funds["opening_balance"],
            "live_balance": funds["net"],
        }

        asyncio.run_coroutine_threadsafe(
            funds_broadcaster.broadcast_to_user(user_id, payload),
            self.loop
        )
