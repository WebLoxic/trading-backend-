# app/services/model_loader.py

import os
import joblib
import logging

log = logging.getLogger("model_loader")

BASE_MODEL = "models/daily_model_base.pkl"
LIVE_MODEL = "models/daily_model_live.pkl"

def load_trend_model():
    """
    IF–ELSE logic:
    - If live (refresh) model exists → use it
    - Else → fallback to base model
    """

    if os.path.exists(LIVE_MODEL):
        log.info("🟢 Using LIVE (refresh) model")
        return joblib.load(LIVE_MODEL)

    log.info("🟡 Using BASE model")
    return joblib.load(BASE_MODEL)
