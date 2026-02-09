# app/indicators/registry.py

from app.indicators.ema import ema_series
from app.indicators.rsi import rsi_series
from app.indicators.macd import macd_series
from app.indicators.supertrend import supertrend

INDICATORS = {
    "ema_9": {
        "type": "series",
        "fn": lambda candles: ema_series(candles, 9),
    },
    "ema_20": {
        "type": "series",
        "fn": lambda candles: ema_series(candles, 20),
    },
    "ema_50": {
        "type": "series",
        "fn": lambda candles: ema_series(candles, 50),
    },
    "rsi": {
        "type": "series",
        "fn": rsi_series,
    },
    "macd": {
        "type": "series",
        "fn": macd_series,
    },
    "supertrend": {
        "type": "candle",   # 🔥 VERY IMPORTANT
        "fn": supertrend,
    },

        # --------------------
    # ML TREND
    # --------------------
    "ml_trend": {
        "type": "external",   # ⚠️ important
        "fn": None,           # computed elsewhere
    },
}

