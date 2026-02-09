


#ai_model_runner.py


import time
import logging
from app.db.redis_client import redis_client
import joblib
import pandas as pd
from collections import deque
from app.indicators.ml_trend import ml_trend

# =====================================================
# LOGGER
# =====================================================
log = logging.getLogger("ai_model_runner")
logging.basicConfig(level=logging.INFO)

# =====================================================
# REDIS
# =====================================================
r = redis_client

# =====================================================
# LOAD MODEL
# =====================================================
MODEL_PATH = "models/daily_model_base.pkl"

model = joblib.load(MODEL_PATH)
FEATURE_NAMES = list(model.feature_names_in_)

log.info("✅ ML model loaded")
log.info("🧠 Features: %s", FEATURE_NAMES)

# =====================================================
# CONSTANTS
# =====================================================
BUFFER_SIZE = 50   # enough for intraday ML context

# =====================================================
# REDIS KEYS
# =====================================================
def candle_stream_key(token, tf):
    return f"candle_stream:{token}:{tf}"

def ai_active_key(token, tf):
    return f"ai:active:{token}:{tf}"

def ai_ml_stream_key(token, tf):
    return f"ai_ml_stream:{token}:{tf}"

def indicator_last_key(token, tf, name):
    return f"indicator:last:{token}:{tf}:{name}"

# =====================================================
# SAFE FLOAT
# =====================================================
def safe_float(v, default=0.0):
    try:
        return float(v)
    except Exception:
        return default

# =====================================================
# READ INDICATOR VALUE (FROM REDIS)
# =====================================================
def get_indicator_value(token, tf, name, default=0.0):
    """
    Reads indicator:last:* value written by indicator_runner
    """
    raw = r.get(indicator_last_key(token, tf, name))
    if not raw:
        return default
    try:
        data = eval(raw) if isinstance(raw, str) else raw
        return safe_float(data.get("value", default))
    except Exception:
        return default

# =====================================================
# CORE RUNNER
# =====================================================
def run_ai_model():
    log.info("🧠 AI MODEL RUNNER STARTED (ML-ONLY)")

    stream_pos = {}
    buffers = {}   # (token, tf) → deque

    while True:
        try:
            # -------------------------------------------------
            # 1️⃣ FIND ACTIVE CONTEXTS (USER CONTROLS THIS)
            # -------------------------------------------------
            contexts = []
            for key in r.scan_iter("ai:active:*:*"):
                _, _, token, tf = key.split(":")
                contexts.append((int(token), tf))

            if not contexts:
                time.sleep(0.5)
                continue

            # -------------------------------------------------
            # 2️⃣ PREPARE STREAMS
            # -------------------------------------------------
            streams = {}
            for token, tf in contexts:
                skey = candle_stream_key(token, tf)
                stream_pos.setdefault(skey, "$")
                streams[skey] = stream_pos[skey]
                buffers.setdefault(
                    (token, tf),
                    deque(maxlen=BUFFER_SIZE)
                )

            # -------------------------------------------------
            # 3️⃣ READ LIVE CANDLES
            # -------------------------------------------------
            data = r.xread(streams, block=1000, count=10)

            for stream, entries in data:
                _, token, tf = stream.split(":")
                token = int(token)

                buf = buffers[(token, tf)]

                for msg_id, candle in entries:
                    stream_pos[stream] = msg_id

                    open_ = safe_float(candle["open"])
                    high_ = safe_float(candle["high"])
                    low_ = safe_float(candle["low"])
                    close_ = safe_float(candle["close"])
                    vol_ = safe_float(candle.get("volume", 0))

                    prev = buf[-1] if buf else None

                    # -------------------------------------------------
                    # 4️⃣ BASE FEATURES (MATCH TRAINING SCHEMA)
                    # -------------------------------------------------
                    features = {
                        "Open": open_,
                        "High": high_,
                        "Low": low_,
                        "Close": close_,
                        "Volume": vol_,
                    }

                    # -------------------------------------------------
                    # 5️⃣ DERIVED REAL-TIME FEATURES
                    # -------------------------------------------------
                    features.update({
                        "return": (
                            (close_ - prev["Close"]) / prev["Close"]
                            if prev and prev["Close"] else 0.0
                        ),
                        "range": high_ - low_,
                        "body": abs(close_ - open_),
                        "volume_change": (
                            vol_ - prev["Volume"]
                            if prev else 0.0
                        ),

                        # -------- INDICATORS (REAL, FROM REDIS) --------
                        "ema_9": get_indicator_value(token, tf, "ema_9"),
                        "rsi_14": get_indicator_value(token, tf, "rsi"),
                        "atr_14": get_indicator_value(token, tf, "atr"),
                        "adx_14": get_indicator_value(token, tf, "adx"),
                        "bb_upper": get_indicator_value(token, tf, "bb_upper", close_),
                        "bb_lower": get_indicator_value(token, tf, "bb_lower", close_),
                        "vwap": get_indicator_value(token, tf, "vwap", close_),
                    })

                    # -------------------------------------------------
                    # 6️⃣ PUSH TO BUFFER (FOR NEXT CANDLE)
                    # -------------------------------------------------
                    buf.append({
                        "Close": close_,
                        "Volume": vol_,
                    })

                    # -------------------------------------------------
                    # 7️⃣ DATAFRAME (STRICT ORDER)
                    # -------------------------------------------------
                    X = pd.DataFrame([features], columns=FEATURE_NAMES)

                    # -------------------------------------------------
                    # 8️⃣ ML PREDICTION
                    # -------------------------------------------------
                    result = ml_trend(model, X)

                    payload = {
                        "token": token,
                        "tf": tf,
                        "time": int(candle["time"]),
                        "up_prob": float(result["up_prob"]),
                        "down_prob": float(result["down_prob"]),
                        "direction": result["direction"],
                        "confidence": float(result.get("confidence", 0)),
                    }

                    r.xadd(ai_ml_stream_key(token, tf), payload)

                    log.info(
                        "🤖 ML | %s %s | up=%.2f down=%.2f dir=%s",
                        token, tf,
                        payload["up_prob"],
                        payload["down_prob"],
                        payload["direction"],
                    )

        except Exception:
            log.exception("🔥 AI MODEL RUNNER ERROR")
            time.sleep(1)

# =====================================================
# ENTRY
# =====================================================
if __name__ == "__main__":
    run_ai_model()
