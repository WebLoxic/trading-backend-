

#positions_ws_routes.py


from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict, Set
import logging

from app.services.positions_sync import PositionsSyncService
from app.kite_client import kite_client

router = APIRouter()
log = logging.getLogger("positions_ws")


class PositionsBroadcaster:
    def __init__(self):
        self.clients: Dict[int, Set[WebSocket]] = {}

    async def connect(self, user_id: int, ws: WebSocket):
        self.clients.setdefault(user_id, set()).add(ws)
        log.info(f"🟢 Positions WS connected | user={user_id}")

    def disconnect(self, user_id: int, ws: WebSocket):
        if user_id in self.clients:
            self.clients[user_id].discard(ws)
            if not self.clients[user_id]:
                del self.clients[user_id]
        log.info(f"🔴 Positions WS disconnected | user={user_id}")

    async def broadcast(self, user_id: int, payload: dict):
        for ws in list(self.clients.get(user_id, [])):
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(user_id, ws)


position_broadcaster = PositionsBroadcaster()


async def get_ws_user_id(ws: WebSocket) -> int | None:
    return 1


@router.websocket("/ws/positions")
async def positions_ws(ws: WebSocket):
    await ws.accept()

    user_id = await get_ws_user_id(ws)
    await position_broadcaster.connect(user_id, ws)

    kite = kite_client.get_user_kite(user_id)
    service = PositionsSyncService(kite, position_broadcaster)
    await service.send_snapshot(user_id)

    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        position_broadcaster.disconnect(user_id, ws)
