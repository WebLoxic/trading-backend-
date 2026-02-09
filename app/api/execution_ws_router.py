

#execution_ws_routes.py


import asyncio
import json
import redis
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

# =====================================================
# LOGGER
# =====================================================
log = logging.getLogger("execution_ws_router")
logging.basicConfig(level=logging.INFO)

# =====================================================
# REDIS
# =====================================================
r = redis.Redis(decode_responses=True)

# =====================================================
# ROUTER
# =====================================================
router = APIRouter(prefix="/ws")

# =====================================================
# GENERIC STREAM → WS HANDLER
# =====================================================
async def stream_ws(websocket: WebSocket, stream_name: str):
    await websocket.accept()
    log.info("🟢 WS connected → %s", stream_name)

    last_id = "0"

    try:
        while True:
            await asyncio.sleep(0.1)

            data = r.xread(
                {stream_name: last_id},
                block=100,
                count=10
            )

            for _, entries in data:
                for msg_id, payload in entries:
                    last_id = msg_id
                    await websocket.send_text(json.dumps(payload))

    except WebSocketDisconnect:
        log.info("🔴 WS disconnected → %s", stream_name)

    except Exception:
        log.exception("🔥 WS ERROR → %s", stream_name)
        await websocket.close()

# =====================================================
# ML PROBABILITIES WS
# =====================================================
@router.websocket("/ml")
async def ws_ml(websocket: WebSocket):
    await stream_ws(websocket, "ai_ml_stream")

# =====================================================
# STRATEGY INTENT WS (BUY / SELL)
# =====================================================
@router.websocket("/strategy")
async def ws_strategy(websocket: WebSocket):
    await stream_ws(websocket, "order_intent_stream")

# =====================================================
# ORDER EXECUTION STATUS WS
# =====================================================
@router.websocket("/execution")
async def ws_execution(websocket: WebSocket):
    await stream_ws(websocket, "execution_stream")

# =====================================================
# EXIT / SL / TARGET WS
# =====================================================
@router.websocket("/exit")
async def ws_exit(websocket: WebSocket):
    await stream_ws(websocket, "order_exit_stream")
