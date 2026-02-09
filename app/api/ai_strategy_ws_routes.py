


# app/api/ai_strategy_ws_routes.py

import json
import time
import asyncio
import logging
from app.db.redis_client import redis_client
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

# =====================================================
# ROUTER
# =====================================================
router = APIRouter()
log = logging.getLogger("ai_strategy_ws")

# =====================================================
# REDIS
# =====================================================
r = redis_client

# =====================================================
# REDIS KEYS
# =====================================================
def ai_active_key(token, tf):
    return f"ai:active:{token}:{tf}"

def ai_ml_stream_key(token, tf):
    return f"ai_ml_stream:{token}:{tf}"

# =====================================================
# WS ENDPOINT
# =====================================================
@router.websocket("/ws/ai/strategy")
async def ai_strategy_ws(ws: WebSocket):
    await ws.accept()
    log.info("🤖 AI Strategy WS connected")

    try:
        init = await ws.receive_json()

        token = int(init["token"])
        tf = init.get("tf", "1m")

        # -------------------------------------------------
        # MARK AI ACTIVE (USER CONTROLLED)
        # -------------------------------------------------
        r.sadd(ai_active_key(token, tf), "ml_trend")

        stream_key = ai_ml_stream_key(token, tf)
        last_id = "$"

        log.info("🧠 AI WS ACTIVE | token=%s tf=%s", token, tf)

        while True:
            data = r.xread(
                {stream_key: last_id},
                block=1000,
                count=5
            )

            for stream, entries in data:
                for msg_id, payload in entries:
                    last_id = msg_id

                    await ws.send_json({
                        "type": "ml_trend",
                        "token": token,
                        "tf": tf,
                        "time": int(payload.get("time", 0)),
                        "up_prob": float(payload.get("up_prob", 0)),
                        "down_prob": float(payload.get("down_prob", 0)),
                        "direction": payload.get("direction", "neutral"),
                        "confidence": float(payload.get("confidence", 0)),
                    })

            await asyncio.sleep(0.05)

    except WebSocketDisconnect:
        log.info("❌ AI Strategy WS disconnected")

    except Exception:
        log.exception("🔥 AI Strategy WS error")

    finally:
        # -------------------------------------------------
        # CLEANUP (VERY IMPORTANT)
        # -------------------------------------------------
        r.delete(ai_active_key(token, tf))
        await ws.close()
