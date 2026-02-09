# app/api/indicator_ws_routes.py

import asyncio
import logging
import redis
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()
log = logging.getLogger("ml_trend_ws")

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

def ai_active_key(token, tf):
    return f"ai:active:{token}:{tf}"

def ai_ml_stream_key(token, tf):
    return f"ai_ml_stream:{token}:{tf}"

@router.websocket("/api/ws/indicators/{token}/{tf}/ml_trend")
async def ml_trend_ws(ws: WebSocket, token: int, tf: str):
    await ws.accept()
    log.info("🧠 ML_TREND WS connected | %s %s", token, tf)

    # ✅ ACTIVATE ML RUNNER
    r.set(ai_active_key(token, tf), 1)

    last_id = "$"

    try:
        while True:
            data = r.xread(
                {ai_ml_stream_key(token, tf): last_id},
                block=1000,
                count=5
            )

            for _, entries in data:
                for msg_id, payload in entries:
                    last_id = msg_id
                    await ws.send_json({
                        "time": int(payload["time"]),
                        "up_prob": float(payload["up_prob"]),
                        "down_prob": float(payload["down_prob"]),
                        "direction": payload["direction"]
                    })

            await asyncio.sleep(0.05)

    except WebSocketDisconnect:
        log.info("❌ ML_TREND WS disconnected")

    finally:
        # 🧹 CLEANUP
        r.delete(ai_active_key(token, tf))
        await ws.close()
