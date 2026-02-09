

# zerodha_token_scheduler.py

"""
Scheduler (Minimal):
  - refresh_kite_token_job:
      Clears Zerodha Kite access token daily
      so user is forced to re-login before market hours.

Why this exists:
  Zerodha access tokens expire.
  This prevents stale-token trading failures.
"""

import os
import logging
from datetime import datetime
import pytz

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

# Kite client (must expose clear_token())
try:
    from .kite_client import kite_client
except Exception:
    kite_client = None

# -------------------------
# Logging
# -------------------------
log = logging.getLogger(__name__)
log.setLevel(os.getenv("SCHEDULER_LOG_LEVEL", "INFO"))

# -------------------------
# Timezone
# -------------------------
IST = pytz.timezone("Asia/Kolkata")

# -------------------------
# Internal state
# -------------------------
_scheduler = None
_REFRESH_JOB_ID = "zerodha_token_refresh_v1"

# -------------------------
# Job: Zerodha token refresh
# -------------------------
def refresh_kite_token_job():
    """
    Daily job:
    Clears stored Zerodha access token.
    User must login again to get a fresh token.
    """
    if not kite_client:
        log.warning("Zerodha kite_client not initialized; skipping token refresh.")
        return {"success": False, "reason": "kite_client_missing"}

    try:
        log.info("🔐 Clearing Zerodha access token (daily refresh).")
        kite_client.clear_token()
        return {"success": True, "cleared": True, "when": datetime.utcnow().isoformat()}
    except Exception as e:
        log.exception("Zerodha token refresh failed")
        return {"success": False, "error": str(e)}

# -------------------------
# Scheduler lifecycle
# -------------------------
def start_scheduler():
    """
    Starts background scheduler with only one job:
    Zerodha token refresh at 08:30 IST daily.
    """
    global _scheduler

    if _scheduler is not None:
        log.info("Scheduler already running.")
        return _scheduler

    _scheduler = BackgroundScheduler(timezone=IST)

    # Remove old job if exists
    try:
        _scheduler.remove_job(_REFRESH_JOB_ID)
    except Exception:
        pass

    # 🕗 Daily at 08:30 AM IST
    _scheduler.add_job(
        func=refresh_kite_token_job,
        trigger=CronTrigger(hour=8, minute=30, timezone=IST),
        id=_REFRESH_JOB_ID,
        name="Zerodha daily token refresh",
        replace_existing=True,
        max_instances=1,
    )

    _scheduler.start()
    log.info("✅ Scheduler started: Zerodha token refresh daily at 08:30 IST")
    return _scheduler

def stop_scheduler():
    global _scheduler
    if _scheduler:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        log.info("🛑 Scheduler stopped.")

def get_scheduler_status():
    """
    Debug / admin helper
    """
    status = {"running": False, "jobs": []}

    if not _scheduler:
        return status

    status["running"] = True
    for job in _scheduler.get_jobs():
        status["jobs"].append({
            "id": job.id,
            "name": job.name,
            "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
        })

    return status
