
#engine.py

from datetime import datetime
from typing import Dict, Any, Optional

from .context import MarketContext


class StrategyEngine:
    """
    Minimal, production-safe strategy engine.
    ML + Sentiment driven.
    """

    def __init__(self, version: str = "v1.0-ml"):
        self.version = version

    def run(
        self,
        context: MarketContext,
        *,
        indicators: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:

        ml = indicators.get("ml_trend")
        sentiment = indicators.get("sentiment")

        # -----------------------------
        # HARD VALIDATION
        # -----------------------------
        if not ml or not sentiment:
            return None

        if "direction" not in ml or "score" not in sentiment:
            return None

        # -----------------------------
        # SIGNAL LOGIC (LOCKED)
        # -----------------------------
        signal = "HOLD"

        if ml["direction"] == "BULLISH" and sentiment["score"] > 0:
            signal = "BUY"

        elif ml["direction"] == "BEARISH" and sentiment["score"] < 0:
            signal = "SELL"

        # -----------------------------
        # STRENGTH (CONFIDENCE)
        # -----------------------------
        strength = min(
            100,
            int(abs(sentiment["score"]) * ml.get("confidence", 50))
        )

        return {
            "signal": signal,
            "strength": strength,
            "ltp": context.ltp,

            "indicators": {
                "ml_trend": ml,
                "sentiment": sentiment
            },

            "meta": {
                "token": context.token,
                "timeframe": context.timeframe,
                "user_id": context.user_id,
                "strategy_version": self.version
            },

            "timestamp": datetime.utcnow().isoformat()
        }
