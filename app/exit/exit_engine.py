

#exit_engine.py

import time
import redis
import json
import logging

from app.exit.exit_rules import check_exit

# =====================================================
# CONFIG
# =====================================================
SL_PCT = 0.005
TARGET_PCT = 0.01

# =====================================================
# REDIS
# =====================================================
r = redis.Redis(decode_responses=True)

# =====================================================
# LOGGER
# =====================================================
log = logging.getLogger("exit_engine_stream")
logging.basicConfig(level=logging.INFO)

ORDER_EXIT_STREAM = "order_exit_stream"

def run_exit_engine():
    log.info("🛑 EXIT ENGINE (STREAM) STARTED")

    while True:
        try:
            for key in r.scan_iter("position:*"):
                token = key.split(":")[1]
                pos = json.loads(r.get(key))

                ltp = r.get(f"ltp:{token}")
                if not ltp:
                    continue

                reason = check_exit(
                    side=pos["side"],
                    entry_price=float(pos["price"]),
                    ltp=float(ltp),
                    sl_pct=SL_PCT,
                    target_pct=TARGET_PCT
                )

                if not reason:
                    continue

                payload = {
                    "token": token,
                    "side": "SELL" if pos["side"] == "BUY" else "BUY",
                    "qty": pos["qty"],
                    "reason": reason,
                    "time": int(time.time())
                }

                r.xadd(ORDER_EXIT_STREAM, payload)

                log.info(
                    "📤 EXIT INTENT | token=%s reason=%s",
                    token, reason
                )

        except Exception:
            log.exception("🔥 EXIT ENGINE ERROR")

        time.sleep(0.3)

if __name__ == "__main__":
    run_exit_engine()
