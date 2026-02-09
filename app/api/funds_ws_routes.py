
#funds_ws_routes.py


from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict, Set
import logging

from app.services.funds_sync import FundsSyncService
from app.kite_client import kite_client

router = APIRouter()
log = logging.getLogger("funds_ws")


class FundsBroadcaster:
    def __init__(self):
        self.clients: Dict[int, Set[WebSocket]] = {}

    async def connect(self, user_id: int, ws: WebSocket):
        self.clients.setdefault(user_id, set()).add(ws)
        log.info(f"🟢 Funds WS connected | user={user_id}")

    def disconnect(self, user_id: int, ws: WebSocket):
        if user_id in self.clients:
            self.clients[user_id].discard(ws)
            if not self.clients[user_id]:
                del self.clients[user_id]
        log.info(f"🔴 Funds WS disconnected | user={user_id}")

    async def broadcast(self, user_id: int, payload: dict):
        for ws in list(self.clients.get(user_id, [])):
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(user_id, ws)


funds_broadcaster = FundsBroadcaster()


async def get_ws_user_id(ws: WebSocket) -> int | None:
    return 1


@router.websocket("/ws/funds")
async def funds_ws(ws: WebSocket):
    await ws.accept()

    user_id = await get_ws_user_id(ws)
    await funds_broadcaster.connect(user_id, ws)

    kite = kite_client.get_user_kite(user_id)
    service = FundsSyncService(kite, funds_broadcaster)
    await service.send_snapshot(user_id)

    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        funds_broadcaster.disconnect(user_id, ws)
