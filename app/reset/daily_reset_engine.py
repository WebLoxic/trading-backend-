
#daily_reset_engine.py

import time
import redis
import logging
from datetime import datetime, timezone, timedelta

from app.risk.risk_manager import RiskManager
from app.journal.trade_journal import log_trade

# =====================================================
# CONFIG
# =====================================================
IST_OFFSET = timedelta(hours=5, minutes=30)
RESET_TIME_HOUR = 9     # 9:00 AM IST
RESET_TIME_MIN = 0

INITIAL_CAPITAL = 100000

# =====================================================
# REDIS
# =====================================================
r = redis.Redis(decode_responses=True)

# =====================================================
# LOGGER
# =====================================================
log = logging.getLogger("daily_reset_engine")
logging.basicConfig(level=logging.INFO)

# =====================================================
# HELPERS
# =====================================================
def ist_now():
    return datetime.now(timezone.utc) + IST_OFFSET

def today_key():
    return ist_now().strftime("%Y-%m-%d")

# =====================================================
# RESET LOGIC
# =====================================================
def perform_daily_reset():
    log.info("🔄 DAILY RESET STARTED")

    # -------------------------------
    # 1️⃣ Reset risk metrics
    # -------------------------------
    r.set("risk:daily_loss", 0)
    r.set("risk:trade_count", 0)

    # -------------------------------
    # 2️⃣ Reset risk manager snapshot
    # -------------------------------
    risk = RiskManager(capital=float(r.get("capital") or INITIAL_CAPITAL))
    r.set("risk:active", 1)

    # -------------------------------
    # 3️⃣ Mark reset done for today
    # -------------------------------
    r.set("last_reset_day", today_key())

    # -------------------------------
    # 4️⃣ Journal entry
    # -------------------------------
    log_trade({
        "type": "SYSTEM",
        "event": "DAILY_RESET",
        "capital": float(r.get("capital") or INITIAL_CAPITAL),
        "reason": "New trading day"
    })

    # -------------------------------
    # 5️⃣ Notify UI (optional WS)
    # -------------------------------
    r.xadd("system_stream", {
        "event": "DAILY_RESET",
        "date": today_key(),
        "time": int(time.time())
    })

    log.info("✅ DAILY RESET COMPLETED")

# =====================================================
# MAIN LOOP (SAFE IDLE)
# =====================================================
def run_daily_reset_engine():
    log.info("🕒 DAILY RESET ENGINE RUNNING")

    while True:
        try:
            now = ist_now()
            last_reset = r.get("last_reset_day")

            # Run only once per day
            if (
                now.hour >= RESET_TIME_HOUR
                and now.minute >= RESET_TIME_MIN
                and last_reset != today_key()
            ):
                perform_daily_reset()
                time.sleep(60)  # avoid double run

            time.sleep(30)

        except Exception:
            log.exception("🔥 DAILY RESET ERROR")
            time.sleep(60)

# =====================================================
# ENTRY
# =====================================================
if __name__ == "__main__":
    run_daily_reset_engine()
