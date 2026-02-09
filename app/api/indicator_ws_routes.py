

#indicator_ws_routes.py


from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.db.redis_client import redis_client
import json
import asyncio
import logging

router = APIRouter()
log = logging.getLogger("indicator_ws")


# =====================================================
# REDIS → WEBSOCKET STREAMER
# =====================================================
async def redis_to_ws(pubsub, ws: WebSocket):
    try:
        while True:
            message = pubsub.get_message(ignore_subscribe_messages=True)

            if message:
                data = json.loads(message["data"])
                await ws.send_json(data)

            await asyncio.sleep(0.01)

    except asyncio.CancelledError:
        pass
    except Exception as e:
        log.exception(f"Redis → WS error: {e}")

# =====================================================
# INDICATOR WS ROUTE
# =====================================================
@router.websocket("/ws/indicators/{token}/{tf}/{indicator}")
async def indicator_ws(ws: WebSocket, token: str, tf: str, indicator: str):

    await ws.accept()
    log.info(f"🟢 Indicator WS connected | {token} | {tf} | {indicator}")

    active_key = f"indicator:active:{token}:{tf}"

    # 🔥 THIS WAS FAILING BEFORE
    redis_client.sadd(active_key, indicator)

    channel = f"indicator:{token}:{tf}:{indicator}"
    pubsub = redis_client.pubsub()
    pubsub.subscribe(channel)

    stream_task = asyncio.create_task(redis_to_ws(pubsub, ws))

    try:
        # Keep alive
        while True:
            await asyncio.sleep(10)

    except WebSocketDisconnect:
        log.info(f"🔴 Indicator WS disconnected | {indicator}")

    finally:
        stream_task.cancel()

        try:
            pubsub.unsubscribe(channel)
            pubsub.close()
        except Exception:
            pass

        redis_client.srem(active_key, indicator)

        try:
            await ws.close()
        except Exception:
            pass

        log.info(f"🛑 Indicator WS cleanup | {indicator}")










