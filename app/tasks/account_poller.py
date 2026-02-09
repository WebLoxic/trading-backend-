
#account_poller.py


import asyncio
from app.services.zerodha_account_service import fetch_account_snapshot
from app.ws.account_broadcaster import account_broadcaster

async def account_polling_loop(user_id: int, interval=3):
    while True:
        try:
            snapshot = fetch_account_snapshot(user_id)
            await account_broadcaster.push(user_id, snapshot)
        except Exception as e:
            print("Account polling error:", e)

        await asyncio.sleep(interval)
