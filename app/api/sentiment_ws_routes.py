

# app/api/sentiment_ws_routes.py

import asyncio
import logging
import redis
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()
log = logging.getLogger("sentiment_ws")

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

def sentiment_active_key(token, tf):
    return f"sentiment:active:{token}:{tf}"

def sentiment_stream_key(token, tf):
    return f"sentiment_stream:{token}:{tf}"

@router.websocket("/api/ws/indicators/{token}/{tf}/sentiment")
async def sentiment_ws(ws: WebSocket, token: int, tf: str):
    await ws.accept()

    # 🔥 MARK ACTIVE
    r.set(sentiment_active_key(token, tf), 1)
    log.info("📰 SENTIMENT WS ACTIVE | token=%s tf=%s", token, tf)

    # ✅ VERY IMPORTANT FIX
    last_id = "0-0"   # NOT "$"

    try:
        while True:
            data = r.xread(
                {sentiment_stream_key(token, tf): last_id},
                block=2000,
                count=5
            )

            for _, entries in data:
                for msg_id, payload in entries:
                    last_id = msg_id

                    await ws.send_json({
                        "time": int(payload["time"]),
                        "score": float(payload["score"]),
                        "label": payload["label"],
                        "source": payload.get("source", "news"),
                    })

            await asyncio.sleep(0.2)

    except WebSocketDisconnect:
        log.info("❌ Sentiment WS disconnected")

    finally:
        r.delete(sentiment_active_key(token, tf))
        await ws.close()
