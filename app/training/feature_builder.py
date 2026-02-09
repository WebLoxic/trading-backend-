


# app/training/feature_builder.py

import pandas as pd
import numpy as np

# ===============================
# INDICATORS (PURE PANDAS)
# ===============================

def ema(series, period=9):
    return series.ewm(span=period, adjust=False).mean()

def rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def atr(df, period=14):
    high_low = df["High"] - df["Low"]
    high_close = np.abs(df["High"] - df["Close"].shift())
    low_close = np.abs(df["Low"] - df["Close"].shift())

    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return tr.rolling(period).mean()

def vwap(df):
    pv = (df["Close"] * df["Volume"]).cumsum()
    vol = df["Volume"].cumsum()
    return pv / vol

def adx(df, period=14):
    plus_dm = df["High"].diff()
    minus_dm = df["Low"].diff().abs()

    tr = atr(df, period)

    plus_di = 100 * (plus_dm.rolling(period).mean() / tr)
    minus_di = 100 * (minus_dm.rolling(period).mean() / tr)

    dx = (abs(plus_di - minus_di) / (plus_di + minus_di)) * 100
    return dx.rolling(period).mean()

def bollinger(df, period=20):
    mid = df["Close"].rolling(period).mean()
    std = df["Close"].rolling(period).std()
    upper = mid + 2 * std
    lower = mid - 2 * std
    return upper, lower

# ===============================
# FEATURE BUILDER
# ===============================

def build_features(df):
    df = df.copy()

    # ---- Price action ----
    df["return"] = df["Close"].pct_change()
    df["range"] = (df["High"] - df["Low"]) / df["Close"]
    df["body"] = (df["Close"] - df["Open"]) / df["Open"]
    df["volume_change"] = df["Volume"].pct_change()

    # ---- Indicators ----
    df["ema_9"] = ema(df["Close"], 9)
    df["rsi_14"] = rsi(df["Close"], 14)
    df["atr_14"] = atr(df, 14)
    df["vwap"] = vwap(df)
    df["adx_14"] = adx(df, 14)

    bb_upper, bb_lower = bollinger(df, 20)
    df["bb_upper"] = bb_upper
    df["bb_lower"] = bb_lower

    df = df.dropna()
    return df
