
# app/services/sentiment_runner.py

import time
import logging
from app.db.redis_client import redis_client
from typing import List, Tuple
from app.indicators.sentiment import get_sentiment
from app.services.news_fetcher import fetch_news_by_token

# =====================================================
# LOGGER
# =====================================================
log = logging.getLogger("sentiment_runner")
logging.basicConfig(level=logging.INFO)

# =====================================================
# REDIS
# =====================================================
r = redis_client

# =====================================================
# REDIS KEYS
# =====================================================
def sentiment_active_key(token: int, tf: str) -> str:
    return f"sentiment:active:{token}:{tf}"

def sentiment_stream_key(token: int, tf: str) -> str:
    return f"sentiment_stream:{token}:{tf}"

# =====================================================
# SCORE → LABEL
# =====================================================
def sentiment_label(score: float) -> str:
    if score > 0.15:
        return "BULLISH"
    if score < -0.15:
        return "BEARISH"
    return "NEUTRAL"

# =====================================================
# CORE RUNNER
# =====================================================
def run_sentiment_runner():
    log.info("📰 SENTIMENT RUNNER STARTED (NEWS + FINBERT)")

    last_run_ts = {}  # (token, tf) → last execution time

    while True:
        try:
            # ---------------------------------------------
            # 1️⃣ FIND ACTIVE SENTIMENT CONTEXTS
            # ---------------------------------------------
            contexts = []
            for key in r.scan_iter("sentiment:active:*:*"):
                _, _, token, tf = key.split(":")
                contexts.append((int(token), tf))

            if not contexts:
                time.sleep(1)
                continue

            # ---------------------------------------------
            # 2️⃣ PROCESS EACH CONTEXT
            # ---------------------------------------------
            for token, tf in contexts:
                now = time.time()
                ctx_key = (token, tf)

                # ⏳ throttle (avoid hammering APIs)
                if ctx_key in last_run_ts and now - last_run_ts[ctx_key] < 30:
                    continue

                last_run_ts[ctx_key] = now

                # -----------------------------------------
                # 3️⃣ FETCH INTRADAY NEWS
                # -----------------------------------------
                headlines: List[str] = fetch_news_by_token(token, tf)

                if not headlines:
                    score = 0.0
                    label = "NEUTRAL"
                    source = "no_news"
                else:
                    # -------------------------------------
                    # 4️⃣ NLP SENTIMENT (FinBERT)
                    # -------------------------------------
                    score = get_sentiment(token, tf)
                    label = sentiment_label(score)
                    source = "news"

                payload = {
                    "time": int(now),
                    "score": round(score, 4),
                    "label": label,
                    "source": source,
                }

                # -----------------------------------------
                # 5️⃣ PUSH TO STREAM
                # -----------------------------------------
                r.xadd(
                    sentiment_stream_key(token, tf),
                    payload,
                    maxlen=200,
                    approximate=True
                )

                log.info(
                    "📰 SENTIMENT | token=%s tf=%s score=%.3f label=%s",
                    token, tf, score, label
                )

            time.sleep(1)

        except Exception as e:
            log.exception("🔥 SENTIMENT RUNNER ERROR: %s", e)
            time.sleep(2)

# =====================================================
# ENTRY
# =====================================================
if __name__ == "__main__":
    run_sentiment_runner()
