
# strength.py


"""
Signal Strength Calculator

Responsibilities:
- Convert ML + sentiment into a 0–100 confidence score
- Deterministic & stateless
- Used by live, backtest & UI
"""

def calculate_signal_strength(
    *,
    ml_trend: dict,
    sentiment: dict
) -> int:
    """
    Returns signal strength between 0 and 100
    """

    # -------------------------
    # HARD VALIDATION
    # -------------------------
    if not ml_trend or "confidence" not in ml_trend:
        return 0

    if not sentiment or "mode" not in sentiment:
        return 0

    # -------------------------
    # BASE SCORE FROM ML
    # -------------------------
    # ML confidence expected 0–1
    base_score = ml_trend["confidence"] * 100

    # -------------------------
    # SENTIMENT BOOST / PENALTY
    # -------------------------
    sentiment_mode = sentiment.get("mode")
    sentiment_score = sentiment.get("score", 0)

    if sentiment_mode in ("BULLISH", "BEARISH"):
        base_score += sentiment_score * 10
    else:  # NEUTRAL
        base_score -= 5

    # -------------------------
    # CLAMP
    # -------------------------
    return max(0, min(100, int(base_score)))
