

#strategy_engine.py 

import time
import redis
import logging
from datetime import datetime

from app.strategy.engine import StrategyEngine
from app.strategy.context import MarketContext
from app.strategy.ml_adapter import ml_predict
from app.strategy.sentiment_adapter import sentiment_score
from app.strategy.position_sizer import calculate_qty

from app.risk.risk_manager import RiskManager

# =====================================================
# CONFIG
# =====================================================
BASE_QTY = 50
INITIAL_CAPITAL = 100000  # TODO: load per-user later

# =====================================================
# REDIS
# =====================================================
r = redis.Redis(decode_responses=True)

# =====================================================
# LOGGER
# =====================================================
log = logging.getLogger("strategy_engine_stream")
logging.basicConfig(level=logging.INFO)

# =====================================================
# STRATEGY ENGINE (PURE BRAIN)
# =====================================================
engine = StrategyEngine(version="v1.0-ml")

# =====================================================
# RISK MANAGER (GLOBAL – PER ENGINE)
# =====================================================
risk_manager = RiskManager(capital=INITIAL_CAPITAL)

# =====================================================
# REDIS KEYS
# =====================================================
def ai_ml_stream_key(token, tf):
    return f"ai_ml_stream:{token}:{tf}"

ORDER_INTENT_STREAM = "order_intent_stream"


# =====================================================
# MAIN LOOP
# =====================================================
def run_strategy_engine():
    log.info("🧠 STRATEGY ENGINE (STREAM) STARTED")

    stream_pos = {}

    while True:
        try:
            # -----------------------------------------
            # 1️⃣ ACTIVE CONTEXTS
            # -----------------------------------------
            contexts = []
            for key in r.scan_iter("ai:active:*:*"):
                _, _, token, tf = key.split(":")
                contexts.append((int(token), tf))

            if not contexts:
                time.sleep(0.5)
                continue

            # -----------------------------------------
            # 2️⃣ READ ML STREAMS
            # -----------------------------------------
            streams = {}
            for token, tf in contexts:
                skey = ai_ml_stream_key(token, tf)
                stream_pos.setdefault(skey, "$")
                streams[skey] = stream_pos[skey]

            data = r.xread(streams, block=1000, count=5)

            for stream, entries in data:
                _, token, tf = stream.split(":")
                token = int(token)

                for msg_id, ml_raw in entries:
                    stream_pos[stream] = msg_id

                    # -----------------------------------------
                    # 🔐 GLOBAL RISK KILL SWITCH
                    # -----------------------------------------
                    if not risk_manager.can_trade():
                        log.warning(
                            "🛑 RISK BLOCK | Trading disabled (daily loss limit hit)"
                        )
                        continue

                    # -----------------------------------------
                    # CONTEXT
                    # -----------------------------------------
                    context = MarketContext(
                        token=token,
                        timeframe=tf,
                        ltp=float(ml_raw.get("ltp", 0)),  # optional
                        user_id=0,  # stream-level engine
                        timestamp=datetime.utcnow(),
                    )

                    # -----------------------------------------
                    # ADAPTERS (STANDARD FORMAT)
                    # -----------------------------------------
                    ml_trend = ml_predict(context.__dict__)
                    sentiment = sentiment_score(context.__dict__)

                    indicators = {
                        "ml_trend": ml_trend,
                        "sentiment": sentiment,
                    }

                    # -----------------------------------------
                    # STRATEGY ENGINE (DECISION)
                    # -----------------------------------------
                    payload = engine.run(
                        context=context,
                        indicators=indicators,
                    )

                    if not payload:
                        continue

                    signal = payload["signal"]

                    if signal not in ("BUY", "SELL"):
                        continue

                    # -----------------------------------------
                    # POSITION SIZING
                    # -----------------------------------------
                    qty = calculate_qty(
                        base_qty=BASE_QTY,
                        sentiment_mode=sentiment["mode"],
                    )

                    if qty <= 0:
                        continue

                    # -----------------------------------------
                    # ORDER INTENT
                    # -----------------------------------------
                    order_intent = {
                        "token": token,
                        "tf": tf,
                        "side": signal,
                        "qty": qty,
                        "strength": payload["strength"],
                        "reason": "ML+Sentiment",
                        "time": int(time.time()),
                    }

                    r.xadd(ORDER_INTENT_STREAM, order_intent)

                    log.info(
                        "📤 ORDER INTENT | token=%s tf=%s side=%s qty=%s strength=%s",
                        token,
                        tf,
                        signal,
                        qty,
                        payload["strength"],
                    )

        except Exception:
            log.exception("🔥 STRATEGY ENGINE ERROR")
            time.sleep(1)


# =====================================================
# ENTRY
# =====================================================
if __name__ == "__main__":
    run_strategy_engine()
