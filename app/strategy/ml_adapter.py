"""
ml_adapter.py
-------------
Adapter for ML model output.

Responsibilities:
- Normalize ML prediction output
- Guarantee deterministic contract
- StrategyEngine-safe
"""

from typing import Dict


def ml_predict(context: Dict) -> Dict:
    """
    Returns ML trend prediction.

    Output contract (FINAL):
    {
        "direction": "BULLISH" | "BEARISH",
        "confidence": float  # 0.0 – 1.0
    }
    """

    # ---------------------------------
    # TODO: replace with real ML model
    # ---------------------------------

    raw_trend = "BULLISH"
    raw_confidence = 0.78

    # ---------------------------------
    # HARD NORMALIZATION
    # ---------------------------------
    direction = raw_trend if raw_trend in ("BULLISH", "BEARISH") else "BULLISH"

    confidence = raw_confidence
    if confidence < 0:
        confidence = 0.0
    elif confidence > 1:
        confidence = 1.0

    return {
        "direction": direction,
        "confidence": round(confidence, 3)
    }
