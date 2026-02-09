# app/training/train_daily_model_refresh.py

import os
import logging
import joblib
import pandas as pd
from pathlib import Path
from datetime import date, timedelta

from dotenv import load_dotenv
from kiteconnect import KiteConnect
from sqlalchemy import text
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

from app.db import SessionLocal
from app.training.fetch_zerodha_data import fetch_zerodha_daily
from app.training.feature_builder import build_features
from app.training.label_builder import build_labels
from app.training.instruments import INSTRUMENTS

# =====================================================
# ENV + LOGGER
# =====================================================
load_dotenv()

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("daily_model_refresh")

# =====================================================
# CONFIG
# =====================================================
MODEL_PATH = Path("models/daily_model_live.pkl")
FROM_DATE = (date.today() - timedelta(days=180)).strftime("%Y-%m-%d")
TO_DATE = date.today().strftime("%Y-%m-%d")

# =====================================================
# ZERODHA AUTH (INLINE)
# =====================================================
def get_kite():
    api_key = os.getenv("KITE_API_KEY")
    if not api_key:
        raise RuntimeError("❌ KITE_API_KEY not found in .env")

    db = SessionLocal()

    row = db.execute(
        text("""
            SELECT access_token
            FROM zerodha_broker_token
            WHERE access_token IS NOT NULL
            ORDER BY updated_at DESC
            LIMIT 1
        """)
    ).fetchone()

    db.close()

    if not row:
        raise RuntimeError("❌ access_token not found in zerodha_broker_token")

    access_token = row[0]

    kite = KiteConnect(api_key=api_key)
    kite.set_access_token(access_token)
    return kite

# =====================================================
# TRAIN MODEL
# =====================================================
def train_model(df: pd.DataFrame):

    if "label" not in df.columns:
        raise ValueError("❌ label column missing")

    X = df.drop(columns=["label", "symbol", "Datetime"], errors="ignore")
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, shuffle=False
    )

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=10,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    acc = accuracy_score(y_test, model.predict(X_test))
    log.info(f"🎯 REFRESH model accuracy: {acc:.4f}")

    return model

# =====================================================
# MAIN
# =====================================================
def main():

    kite = get_kite()
    frames = []

    log.info("🔁 Fetching Zerodha DAILY recent data (REFRESH)")

    for symbol, token in INSTRUMENTS.items():
        try:
            df = fetch_zerodha_daily(
                kite,
                instrument_token=token,
                from_date=FROM_DATE,
                to_date=TO_DATE
            )

            if df.empty:
                continue

            df["symbol"] = symbol
            df = build_features(df)
            df = build_labels(df)

            frames.append(df)
            log.info(f"🔁 {symbol} rows: {len(df)}")

        except Exception as e:
            log.error(f"❌ {symbol} failed: {e}")

    if not frames:
        log.error("❌ No data available for REFRESH training")
        return

    final_df = pd.concat(frames, ignore_index=True)
    log.info(f"📊 REFRESH dataset shape: {final_df.shape}")

    model = train_model(final_df)

    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    log.info(f"💾 LIVE model saved at {MODEL_PATH}")

# =====================================================
if __name__ == "__main__":
    main()
