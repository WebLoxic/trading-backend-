"""
sentiment_adapter.py
--------------------
Adapter for sentiment analysis output.

Responsibilities:
- Normalize sentiment signal
- Convert external sentiment to strategy-safe format
"""

from typing import Dict


def sentiment_score(context: Dict) -> Dict:
    """
    Returns sentiment regime.

    Output contract (FINAL):
    {
        "mode": "BULLISH" | "BEARISH" | "NEUTRAL" | "NO_TRADE",
        "score": float   # -1.0 – +1.0
    }
    """

    # ---------------------------------
    # TODO: replace with real sentiment service
    # ---------------------------------

    raw_bias = "POSITIVE"
    raw_score = 0.62

    # ---------------------------------
    # NORMALIZATION
    # ---------------------------------
    if raw_bias == "POSITIVE":
        mode = "BULLISH"
    elif raw_bias == "NEGATIVE":
        mode = "BEARISH"
    else:
        mode = "NEUTRAL"

    score = raw_score
    if score < -1:
        score = -1.0
    elif score > 1:
        score = 1.0

    return {
        "mode": mode,
        "score": round(score, 3)
    }
