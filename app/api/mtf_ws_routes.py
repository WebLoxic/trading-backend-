#mtf_ws_routes.py


import json
import asyncio
import logging
import threading
from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from app.db.redis_client import redis_client
from app.services.candle_aggregator import TIMEFRAME_SECONDS

# =====================================================
# LOGGING
# =====================================================
log = logging.getLogger("mtf_ws")

# =====================================================
# ROUTER
# =====================================================
router = APIRouter()

# =====================================================
# TIMEZONE
# =====================================================
IST = ZoneInfo("Asia/Kolkata")

# =====================================================
# HELPERS
# =====================================================
def floor_time(ts: int, interval: int) -> int:
    return ts - (ts % interval)


def floor_month(dt: datetime) -> int:
    return int(
        dt.replace(
            day=1,
            hour=0,
            minute=0,
            second=0,
            microsecond=0
        ).timestamp()
    )

# =====================================================
# REDIS LISTENER (BLOCKING → THREAD)
# =====================================================
def redis_listener(pubsub, on_message, stop_event):
    try:
        for msg in pubsub.listen():
            if stop_event.is_set():
                break

            if msg["type"] != "message":
                continue

            on_message(msg)

    except Exception as e:
        log.exception(f"❌ Redis listener error: {e}")

    finally:
        try:
            pubsub.close()
        except Exception:
            pass

        log.info("🧹 Redis pubsub closed")

# =====================================================
# WEBSOCKET: LIVE MTF
# =====================================================
@router.websocket("/ws/mtf/{token}")
async def mtf_websocket(
    websocket: WebSocket,
    token: int,
    tf: str = Query("5m"),
):
    """
    LIVE multi-timeframe WebSocket

    Example:
    ws://localhost:8000/api/ws/mtf/2953217?tf=5m
    """

    await websocket.accept()
    log.info(f"🟢 MTF WS connected | token={token} | tf={tf}")

    # -------------------------------------------------
    # VALIDATE TF
    # -------------------------------------------------
    if tf not in TIMEFRAME_SECONDS:
        await websocket.send_json({
            "type": "error",
            "message": f"Unsupported timeframe: {tf}"
        })
        await websocket.close()
        return

    interval = TIMEFRAME_SECONDS[tf]

    # -------------------------------------------------
    # REDIS SUBSCRIBE (EXACT CHANNEL)
    # -------------------------------------------------
    pubsub = redis_client.pubsub()
    pubsub.subscribe(f"candle:{token}")

    loop = asyncio.get_running_loop()
    stop_event = threading.Event()
    forming = None

    # -------------------------------------------------
    # MESSAGE HANDLER
    # -------------------------------------------------
    def on_message(msg):
        nonlocal forming

        try:
            raw = json.loads(msg["data"])
        except Exception:
            return

        ts = raw["time"]

        # ------------------------------
        # BUCKET CALCULATION
        # ------------------------------
        if tf == "1M":
            bucket = floor_month(datetime.fromtimestamp(ts, IST))
        else:
            bucket = floor_time(ts, interval)

        # ------------------------------
        # AGGREGATE
        # ------------------------------
        if not forming or forming["time"] != bucket:
            forming = {
                "time": bucket,
                "open": raw["open"],
                "high": raw["high"],
                "low": raw["low"],
                "close": raw["close"],
                "volume": raw.get("volume", 0),
            }
        else:
            forming["high"] = max(forming["high"], raw["high"])
            forming["low"] = min(forming["low"], raw["low"])
            forming["close"] = raw["close"]
            forming["volume"] += raw.get("volume", 0)

        # ------------------------------
        # THREAD → ASYNC SAFE SEND
        # ------------------------------
        future = asyncio.run_coroutine_threadsafe(
            websocket.send_json({
                "type": "candle",
                "data": forming
            }),
            loop
        )

        try:
            future.result(timeout=1)
        except Exception:
            stop_event.set()

    # -------------------------------------------------
    # START REDIS THREAD
    # -------------------------------------------------
    t = threading.Thread(
        target=redis_listener,
        args=(pubsub, on_message, stop_event),
        daemon=True
    )
    t.start()

    # -------------------------------------------------
    # KEEP WS ALIVE (NO BLOCKING)
    # -------------------------------------------------
    try:
        while not stop_event.is_set():
            await asyncio.sleep(30)

    except WebSocketDisconnect:
        log.info(f"🔴 MTF WS disconnected | token={token} | tf={tf}")

    except Exception as e:
        log.exception(f"❌ MTF WS error: {e}")

    finally:
        stop_event.set()
        log.info(f"🛑 MTF WS cleanup done | token={token} | tf={tf}")
