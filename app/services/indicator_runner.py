
#indicator_runner.py 

import time
import json
import logging
from app.db.redis_client import redis_client
from collections import deque

from app.indicators.registry import INDICATORS

# =====================================================
# LOGGER
# =====================================================
log = logging.getLogger("indicator_runner")
logging.basicConfig(level=logging.INFO)

# =====================================================
# REDIS
# =====================================================
r = redis_client


# =====================================================
# TF MAP (base = 1m)
# =====================================================
TF_MAP = {
    "1m": 1,
    "2m": 2,
    "3m": 3,
    "5m": 5,
    "10m": 10,
    "15m": 15,
}

# =====================================================
# REDIS KEYS
# =====================================================
def candle_stream_key(token):
    return f"candle_stream:{token}:1m"

def active_indicator_key(token, tf):
    return f"indicator:active:{token}:{tf}"

def indicator_pub_key(token, tf, name):
    return f"indicator:{token}:{tf}:{name}"

def indicator_last_key(token, tf, name):
    return f"indicator:last:{token}:{tf}:{name}"

# =====================================================
# AGGREGATE CANDLES (1m → TF)
# =====================================================
def aggregate_candles(candles):
    return {
        "time": candles[-1]["time"],
        "open": candles[0]["open"],
        "high": max(c["high"] for c in candles),
        "low": min(c["low"] for c in candles),
        "close": candles[-1]["close"],
        "volume": sum(c.get("volume", 0) for c in candles),
    }

# =====================================================
# CORE RUNNER
# =====================================================
def run_indicator_engine():
    log.info("🧠 INDICATOR RUNNER STARTED (FINAL / PRODUCTION)")

    stream_pos = {}
    buffers = {}   # (token, tf) -> deque

    while True:
        try:
            # ------------------------------------------------
            # 1️⃣ FIND ACTIVE CONTEXTS (ONLY UI-OPENED)
            # ------------------------------------------------
            contexts = set()
            for key in r.scan_iter("indicator:active:*:*"):
                _, _, token, tf = key.split(":")
                if tf in TF_MAP and r.smembers(key):
                    contexts.add((int(token), tf))

            if not contexts:
                time.sleep(0.3)
                continue

            # ------------------------------------------------
            # 2️⃣ READ 1m STREAMS
            # ------------------------------------------------
            streams = {}
            for token, _ in contexts:
                skey = candle_stream_key(token)
                if skey not in stream_pos:
                    stream_pos[skey] = "$"
                streams[skey] = stream_pos[skey]

            data = r.xread(streams, block=1000, count=20)
            if not data:
                continue

            # ------------------------------------------------
            # 3️⃣ PROCESS CANDLES
            # ------------------------------------------------
            for stream, entries in data:
                _, token, _ = stream.split(":")
                token = int(token)

                for msg_id, candle in entries:
                    stream_pos[stream] = msg_id

                    c1m = {
                        "time": int(candle["time"]),
                        "open": float(candle["open"]),
                        "high": float(candle["high"]),
                        "low": float(candle["low"]),
                        "close": float(candle["close"]),
                        "volume": float(candle.get("volume", 0)),
                    }

                    # -----------------------------------------
                    # 4️⃣ MULTI-TF LOOP
                    # -----------------------------------------
                    for tf, size in TF_MAP.items():
                        ctx = (token, tf)
                        if ctx not in contexts:
                            continue

                        buffers.setdefault(ctx, deque(maxlen=500))
                        buf = buffers[ctx]
                        buf.append(c1m)

                        if len(buf) < size or len(buf) % size != 0:
                            continue

                        candle_tf = aggregate_candles(list(buf)[-size:])

                        active = r.smembers(active_indicator_key(token, tf))
                        if not active:
                            continue

                        # -----------------------------------------
                        # 5️⃣ RUN INDICATORS
                        # -----------------------------------------
                        for name in active:
                            meta = INDICATORS.get(name)
                            if not meta:
                                continue

                            try:
                                # ========= STRATEGY =========
                                if meta["type"] == "strategy":
                                    meta["fn"](token, tf, candle_tf)
                                    continue

                                # ========= CANDLE =========
                                if meta["type"] == "candle":
                                    value = meta["fn"](token, tf, candle_tf)

                                # ========= SERIES =========
                                else:
                                    if len(buf) < 30:
                                        continue
                                    value = meta["fn"](list(buf))

                                if value is None:
                                    continue

                                payload = json.dumps({
                                    "time": candle_tf["time"],
                                    "value": value
                                })

                                r.set(
                                    indicator_last_key(token, tf, name),
                                    payload
                                )
                                r.publish(
                                    indicator_pub_key(token, tf, name),
                                    payload
                                )

                                log.info(
                                    "📊 %s | %s | %s | %s",
                                    name, token, tf, value
                                )

                            except Exception as e:
                                log.exception(
                                    f"❌ Indicator error | {name} | {token} | {tf} | {e}"
                                )

        except Exception as e:
            log.exception(f"🔥 Indicator runner loop error: {e}")
            time.sleep(1)

# =====================================================
# ENTRY
# =====================================================
if __name__ == "__main__":
    run_indicator_engine()
