
#ai_feature_engine.py 

def build_ai_features(candle: dict, indicators: dict, sentiment: float = 0.0):
    """
    MUST MATCH training feature set EXACTLY (count + names)
    Missing values are safely filled with 0.0
    """

    open_ = candle["open"]
    high = candle["high"]
    low = candle["low"]
    close = candle["close"]
    volume = candle["volume"]

    features = {
        # =====================
        # OHLCV
        # =====================
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "volume": volume,

        # =====================
        # Price Action
        # =====================
        "return": indicators.get("return", 0.0),
        "range": indicators.get("range", 0.0),
        "body": indicators.get("body", 0.0),
        "volume_change": indicators.get("volume_change", 0.0),

        # =====================
        # Indicators (DAILY TRAINED)
        # =====================
        "ema_9": indicators.get("ema_9", 0.0),
        "rsi_14": indicators.get("rsi_14", 0.0),
        "atr_14": indicators.get("atr_14", 0.0),
        "vwap": indicators.get("vwap", 0.0),
        "adx_14": indicators.get("adx_14", 0.0),
        "bb_upper": indicators.get("bb_upper", 0.0),
        "bb_lower": indicators.get("bb_lower", 0.0),
    }

    return features
