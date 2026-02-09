"""
evaluator.py
------------
Post-signal evaluation utilities.

Responsibilities:
- Evaluate signal quality
- Provide analytics-friendly metrics
- NO decision making
- NO live execution dependency
"""

from typing import Dict


def evaluate_signal_quality(
    *,
    signal: str,
    ml_trend: Dict,
    sentiment: Dict
) -> Dict[str, float]:
    """
    Evaluates how strong / clean a signal is.

    Returns metrics useful for:
    - Backtest analytics
    - Strategy optimization
    - UI explanation
    """

    if signal == "HOLD":
        return {
            "quality": 0.0,
            "ml_alignment": 0.0,
            "sentiment_alignment": 0.0
        }

    # -----------------------------
    # ML ALIGNMENT
    # -----------------------------
    ml_conf = ml_trend.get("confidence", 0)
    ml_alignment = ml_conf if ml_conf <= 1 else ml_conf / 100

    # -----------------------------
    # SENTIMENT ALIGNMENT
    # -----------------------------
    sentiment_score = abs(sentiment.get("score", 0))
    sentiment_alignment = min(1.0, sentiment_score)

    # -----------------------------
    # FINAL QUALITY SCORE (0–1)
    # -----------------------------
    quality = round(
        (ml_alignment * 0.7) + (sentiment_alignment * 0.3),
        3
    )

    return {
        "quality": quality,
        "ml_alignment": round(ml_alignment, 3),
        "sentiment_alignment": round(sentiment_alignment, 3)
    }
