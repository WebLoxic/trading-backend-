# app/indicators/sentiment.py

from typing import List
from app.services.nlp_model import analyze_sentiment

# =====================================================
# SENTIMENT INDICATOR (PURE FUNCTION)
# =====================================================
def sentiment_score(headlines: List[str]) -> float:
    """
    Calculate sentiment score from news headlines.

    Input:
        headlines: List of news titles (already filtered)

    Output:
        float between -1.0 (bearish) and +1.0 (bullish)

    NOTE:
    - No API calls here
    - No Redis here
    - No token / tf logic here
    - Pure indicator logic only
    """

    if not headlines:
        return 0.0

    try:
        score = analyze_sentiment(headlines)
        return round(float(score), 4)
    except Exception:
        # Fail-safe → neutral sentiment
        return 0.0


