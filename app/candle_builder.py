


# app/candle_builder.py

import json
import time
import logging
from app.db.redis_client import redis_client
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import text
from app.db import SessionLocal

log = logging.getLogger("candle_builder")

# =========================
# CONFIG
# =========================
IST = ZoneInfo("Asia/Kolkata")
INTERVAL = 60  # 1 minute candles

#redis
r = redis_client

# =========================
# STATE (IN-MEMORY)
# =========================
CANDLES = {}        # token -> active candle
LAST_VOLUME = {}   # token -> last cumulative volume
STREAM_POS = {}    # token -> last redis stream id
TOKENS = set()     # active tokens


# =========================
# HELPERS
# =========================
def floor_minute_epoch(ts: int) -> int:
    """Return candle open time (epoch seconds)"""
    return ts - (ts % INTERVAL)


def market_open(epoch_ts: int) -> bool:
    """NSE market hours: 09:15–15:30 IST"""
    ts = datetime.fromtimestamp(epoch_ts, IST)
    m = ts.hour * 60 + ts.minute
    return 555 <= m <= 930


# =========================
# DB SAVE (1m BASE CANDLE)
# =========================
def save_candle(token: int, c: dict):
    db = SessionLocal()
    try:
        db.execute(
            text("""
                INSERT INTO zerodha_candles_1m
                (instrument_token, candle_time, open, high, low, close, volume)
                VALUES
                (:t, to_timestamp(:ct), :o, :h, :l, :c, :v)
                ON CONFLICT (instrument_token, candle_time) DO NOTHING
            """),
            {
                "t": token,
                "ct": c["time"],
                "o": c["open"],
                "h": c["high"],
                "l": c["low"],
                "c": c["close"],
                "v": c["volume"],
            }
        )
        db.commit()

        log.info(
            "🕯️ saved 1m candle | token=%s | %s",
            token,
            datetime.fromtimestamp(c["time"], IST)
        )
    finally:
        db.close()


# =========================
# REDIS PUBLISH (UI WS)
# =========================
def publish_candle(token: int, c: dict):
    payload = {
        "time": c["time"],
        "open": c["open"],
        "high": c["high"],
        "low": c["low"],
        "close": c["close"],
        "volume": c["volume"],
    }

    log.info(f"📤 REDIS PUBLISH candle:{token} → {payload}")
    r.publish(f"candle:{token}", json.dumps(payload))


# =========================
# REDIS STREAM (🔥 MTF INPUT)
# =========================
def stream_candle(token: int, c: dict):
    """
    Push CLOSED 1m candle to Redis Stream
    Used by live_mtf_runner
    """
    r.xadd(
        f"candle_stream:{token}:1m",
        {
            "time": c["time"],
            "open": c["open"],
            "high": c["high"],
            "low": c["low"],
            "close": c["close"],
            "volume": c["volume"],
        }
    )

    log.info(
        f"📥 STREAM XADD candle_stream:{token}:1m | "
        f"{datetime.fromtimestamp(c['time'], IST)}"
    )


# =========================
# CORE LOOP (REDIS STREAM)
# =========================
def build_candles():
    log.info("🕯️ REAL-TIME Candle Builder STARTED (Redis Streams)")

    while True:
        try:
            # -------------------------------------------------
            # 1️⃣ DISCOVER STREAMS ONCE
            # -------------------------------------------------
            if not TOKENS:
                for key in r.scan_iter("tick_stream:*"):
                    token = int(key.split(":")[1])
                    TOKENS.add(token)
                    STREAM_POS[token] = "$"

                if not TOKENS:
                    time.sleep(0.2)
                    continue

            # -------------------------------------------------
            # 2️⃣ BUILD STREAM MAP
            # -------------------------------------------------
            streams = {
                f"tick_stream:{token}": STREAM_POS[token]
                for token in TOKENS
            }

            # -------------------------------------------------
            # 3️⃣ BLOCKING READ (LIVE)
            # -------------------------------------------------
            data = r.xread(streams, block=0, count=100)

            for stream, entries in data:
                token = int(stream.split(":")[1])

                for msg_id, tick in entries:
                    STREAM_POS[token] = msg_id

                    ts = int(tick["ts"])            # epoch (UTC)
                    price = float(tick["price"])
                    cum_vol = int(tick.get("volume", 0))

                    if not market_open(ts):
                        continue

                    candle_time = floor_minute_epoch(ts)

                    # -------------------------
                    # VOLUME DELTA
                    # -------------------------
                    prev = LAST_VOLUME.get(token)
                    delta_vol = 0 if prev is None else max(cum_vol - prev, 0)
                    LAST_VOLUME[token] = cum_vol

                    candle = CANDLES.get(token)

                    # -------------------------
                    # NEW MINUTE → CLOSE OLD
                    # -------------------------
                    if not candle or candle["time"] != candle_time:
                        if candle:
                            save_candle(token, candle)
                            publish_candle(token, candle)
                            stream_candle(token, candle)   # 🔥 MTF FIX

                        CANDLES[token] = {
                            "time": candle_time,
                            "open": price,
                            "high": price,
                            "low": price,
                            "close": price,
                            "volume": delta_vol,
                        }

                    # -------------------------
                    # UPDATE CURRENT CANDLE
                    # -------------------------
                    else:
                        candle["high"] = max(candle["high"], price)
                        candle["low"] = min(candle["low"], price)
                        candle["close"] = price
                        candle["volume"] += delta_vol

        except Exception as e:
            log.exception(f"❌ Candle builder error: {e}")
            time.sleep(1)


# =========================
# ENTRYPOINT
# =========================
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    build_candles()
