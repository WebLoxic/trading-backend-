"""
strategy_registry.py
--------------------
Single source of truth for all trading strategies.

Used by:
- Live strategy runner
- Stream strategy engine
- Backtesting engine
- Strategy marketplace
"""

from typing import Dict

from app.strategy.engine import StrategyEngine


STRATEGY_REGISTRY: Dict[str, dict] = {
    "ML_SENTIMENT_V1": {
        "engine": StrategyEngine,
        "version": "v1.0-ml",
        "description": "ML + Sentiment based directional strategy",
        "indicators": ["ml_trend", "sentiment"],
        "enabled": True,
    },

    # 🔮 Future strategies (disabled by default)
    # "EMA_RSI_V2": {
    #     "engine": StrategyEngine,
    #     "version": "v2.0-ema-rsi",
    #     "description": "EMA + RSI confirmation strategy",
    #     "indicators": ["ema", "rsi"],
    #     "enabled": False,
    # },
}
