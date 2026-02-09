# app/training/load_daily_model.py

import joblib
from pathlib import Path

BASE_MODEL = Path("models/daily_model_base.pkl")
LIVE_MODEL = Path("models/daily_model_live.pkl")

def load_daily_model():
    if LIVE_MODEL.exists():
        return joblib.load(LIVE_MODEL)
    return joblib.load(BASE_MODEL)
