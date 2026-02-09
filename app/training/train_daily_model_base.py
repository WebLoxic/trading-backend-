
#train_daily_model_base.py


import os
import logging
import joblib
import pandas as pd
from datetime import datetime, timedelta

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

from app.training.fetch_zerodha_data import fetch_zerodha_daily
from app.training.feature_builder import build_features
from app.training.label_builder import build_labels
from app.db import SessionLocal
from sqlalchemy import text
from kiteconnect import KiteConnect
from dotenv import load_dotenv

# =====================================================
# ENV + LOGGER
# =====================================================
load_dotenv()

log = logging.getLogger("daily_model_base")
logging.basicConfig(level=logging.INFO)

# =====================================================
# CONFIG
# =====================================================
SYMBOLS = [
    "RELIANCE",
    "TCS",
    "INFY",
    "ONGC",
    "ICICIBANK",
    "HDFCBANK",
    "SBIN",
]

FROM_DATE = datetime.now() - timedelta(days=3000)
TO_DATE = datetime.now()

MODEL_PATH = "models/daily_model_base.pkl"

# 🔥 CLEAN FEATURE LIST (NO future_close)
FEATURE_COLS = [
    "Open", "High", "Low", "Close", "Volume",
    "return", "range", "body", "volume_change",
    "ema_9", "rsi_14", "atr_14",
    "vwap", "adx_14", "bb_upper", "bb_lower",
]

# =====================================================
# ZERODHA SESSION
# =====================================================
def get_kite():
    api_key = os.getenv("KITE_API_KEY")
    if not api_key:
        raise RuntimeError("❌ KITE_API_KEY missing")

    db = SessionLocal()
    row = db.execute(
        text("""
            SELECT access_token
            FROM zerodha_broker_token
            ORDER BY updated_at DESC
            LIMIT 1
        """)
    ).fetchone()
    db.close()

    if not row:
        raise RuntimeError("❌ No Zerodha access token found in DB")

    kite = KiteConnect(api_key=api_key)
    kite.set_access_token(row[0])
    return kite

# =====================================================
# MAIN TRAINING
# =====================================================
def main():
    log.info("📥 Fetching Zerodha DAILY historical data (BASE)")

    kite = get_kite()
    all_frames = []

    for sym in SYMBOLS:
        try:
            df = fetch_zerodha_daily(kite, sym, FROM_DATE, TO_DATE)
            if df.empty:
                continue

            df["symbol"] = sym
            all_frames.append(df)
            log.info("✅ %s rows: %d", sym, len(df))

        except Exception as e:
            log.error("❌ %s failed: %s", sym, e)

    if not all_frames:
        log.error("❌ No data available for BASE training")
        return

    df = pd.concat(all_frames).sort_index()
    log.info("📊 Raw dataset shape: %s", df.shape)

    # -------------------------------------------------
    # FEATURES + LABELS
    # -------------------------------------------------
    df = build_features(df)
    df = build_labels(df)

    # -------------------------------------------------
    # STRICT FEATURE SELECTION (NO LEAK)
    # -------------------------------------------------
    X = df[FEATURE_COLS]
    y = df["label"]

    # -------------------------------------------------
    # TRAIN / TEST
    # -------------------------------------------------
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, shuffle=False
    )

    model = RandomForestClassifier(
        n_estimators=400,
        max_depth=12,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    # -------------------------------------------------
    # EVALUATION
    # -------------------------------------------------
    preds = model.predict(X_test)
    acc = accuracy_score(y_test, preds)

    log.info("🎯 BASE model accuracy (LEAK-FREE): %.4f", acc)

    # -------------------------------------------------
    # SAVE MODEL
    # -------------------------------------------------
    os.makedirs("models", exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    log.info("💾 BASE model saved at %s", MODEL_PATH)

    # -------------------------------------------------
    # SANITY CHECK
    # -------------------------------------------------
    log.info("🧠 Model feature count: %d", len(model.feature_names_in_))
    log.info("🧠 Model features: %s", list(model.feature_names_in_))

# =====================================================
# ENTRY
# =====================================================
if __name__ == "__main__":
    main()
