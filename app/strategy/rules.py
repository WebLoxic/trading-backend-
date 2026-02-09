"""
rules.py
---------
FINAL RULE ENGINE (ML + SENTIMENT ONLY)

Responsibilities:
- Decide BUY / SELL / HOLD
- Fully deterministic
- Explainable (reasons)
- Used by LIVE + BACKTEST

Non-Responsibilities:
- Indicator calculation
- Position sizing
- Risk checks
"""

from typing import Dict, List, Tuple
from .config import STRATEGY_CONFIG


def decide_signal(
    *,
    ml_trend: Dict,
    sentiment: Dict
) -> Tuple[str, List[str]]:
    """
    Returns:
        signal: BUY / SELL / HOLD
        reasons: list[str]
    """

    reasons: List[str] = []

    # -----------------------------
    # HARD VALIDATION
    # -----------------------------
    if not ml_trend or not sentiment:
        return "HOLD", ["Missing ML or sentiment data"]

    direction = ml_trend.get("direction")
    confidence = ml_trend.get("confidence", 0)

    sentiment_mode = sentiment.get("mode")
    sentiment_score = sentiment.get("score", 0)

    # -----------------------------
    # GLOBAL SENTIMENT BLOCK
    # -----------------------------
    if sentiment_mode == "NO_TRADE":
        return "HOLD", ["Sentiment regime = NO_TRADE"]

    # -----------------------------
    # BUY RULE
    # -----------------------------
    if (
        direction == "BULLISH"
        and confidence >= STRATEGY_CONFIG["buy"]["ml_confidence"]
        and sentiment_mode == "BULLISH"
    ):
        reasons.append(
            f"ML bullish (confidence={confidence})"
        )
        reasons.append(
            f"Sentiment bullish (score={sentiment_score})"
        )
        return "BUY", reasons

    # -----------------------------
    # SELL RULE
    # -----------------------------
    if (
        direction == "BEARISH"
        and confidence >= STRATEGY_CONFIG["sell"]["ml_confidence"]
        and sentiment_mode == "BEARISH"
    ):
        reasons.append(
            f"ML bearish (confidence={confidence})"
        )
        reasons.append(
            f"Sentiment bearish (score={sentiment_score})"
        )
        return "SELL", reasons

    # -----------------------------
    # DEFAULT
    # -----------------------------
    return "HOLD", ["No rule satisfied"]
