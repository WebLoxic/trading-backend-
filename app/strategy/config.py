"""
config.py
---------
Central configuration for strategy rules.

NOTE:
- Phase-01 / Phase-02 removed
- Only ML + Sentiment parameters remain
"""

STRATEGY_CONFIG = {
    "buy": {
        # Minimum ML confidence required for BUY
        "ml_confidence": 0.65,

        # Sentiment regime must be BULLISH
        "sentiment_mode": "BULLISH"
    },

    "sell": {
        # Minimum ML confidence required for SELL
        "ml_confidence": 0.65,

        # Sentiment regime must be BEARISH
        "sentiment_mode": "BEARISH"
    }
}
