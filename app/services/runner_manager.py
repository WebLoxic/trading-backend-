
#runner_manager.py 

import os
import sys
import logging
import subprocess
import threading

log = logging.getLogger("runner_manager")

# =====================================================
# SAFE THREAD START (LIGHTWEIGHT ONLY)
# =====================================================
def start_thread(target, name):
    t = threading.Thread(
        target=target,
        name=name,
        daemon=True
    )
    t.start()
    log.info("🚀 %s started (thread)", name)

# =====================================================
# SAFE SUBPROCESS START (ML / TORCH / HEAVY)
# =====================================================
def start_process(module, name):
    log.info("🚀 %s started (process)", name)

    subprocess.Popen(
        [sys.executable, "-m", module],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        if os.name == "nt" else 0
    )

# =====================================================
# ENTRY
# =====================================================
def start_all_runners():
    """
    Starts all background engines safely
    """

    # 🚨 Avoid duplicate runners during uvicorn reload
    if os.getenv("RUN_MAIN") != "true" and os.getenv("UVICORN_RELOAD") == "true":
        log.info("⏭️ Skipping runners in reload child process")
        return

    log.info("🔥 Runner Manager starting all engines")

    # ---------------------------------
    # Indicator Engine (lightweight)
    # ---------------------------------
    from app.services.indicator_runner import run_indicator_engine
    start_thread(run_indicator_engine, "indicator_runner")

    # ---------------------------------
    # AI / ML / Sentiment (HEAVY)
    # ---------------------------------
    start_process("app.services.ai_model_runner", "ai_model_runner")
    start_process("app.services.ml_indicator_bridge", "ml_indicator_bridge")
    start_process("app.services.sentiment_runner", "sentiment_runner")
