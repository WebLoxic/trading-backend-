

#orders_ws_routes.py 

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import logging

from app.services.orders_sync import OrdersSyncService
from app.kite_client import kite_client

router = APIRouter()
log = logging.getLogger("orders_ws")


# =========================
# 🔊 BROADCASTER
# =========================
class OrdersBroadcaster:
    def __init__(self):
        self.clients = {}

    async def connect(self, user_id: int, ws: WebSocket):
        self.clients.setdefault(user_id, set()).add(ws)
        log.info(f"🟢 Orders WS connected | user={user_id}")

    def disconnect(self, user_id: int, ws: WebSocket):
        self.clients.get(user_id, set()).discard(ws)
        log.info(f"🔴 Orders WS disconnected | user={user_id}")

    async def send(self, user_id: int, payload: dict):
        for ws in list(self.clients.get(user_id, [])):
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(user_id, ws)


order_broadcaster = OrdersBroadcaster()


# =========================
# DEV USER RESOLUTION
# =========================
async def get_ws_user_id(ws: WebSocket) -> int:
    return 1   # DEV MODE


# =========================
# WS ROUTE
# =========================
@router.websocket("/ws/orders")
async def orders_ws(ws: WebSocket):
    await ws.accept()

    user_id = await get_ws_user_id(ws)
    await order_broadcaster.connect(user_id, ws)

    try:
        # ✅ SNAPSHOT ON CONNECT
        kite = kite_client.get_user_kite(user_id)
        service = OrdersSyncService(kite, order_broadcaster)
        await service.send_snapshot(user_id)

        log.info(f"📦 Orders snapshot sent on connect | user={user_id}")

        # keep alive
        while True:
            await ws.receive_text()

    except WebSocketDisconnect:
        pass
    finally:
        order_broadcaster.disconnect(user_id, ws)
