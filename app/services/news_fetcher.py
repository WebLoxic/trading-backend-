
#news_fetcher.py 

import os
import json
import time
import logging
import requests
import redis
from typing import List

from app.services.symbol_resolver import get_symbol_by_token

# =====================================================
# LOGGER
# =====================================================
log = logging.getLogger("news_fetcher")

# =====================================================
# REDIS
# =====================================================
r = redis.Redis(host="localhost", port=6379, decode_responses=True)

# =====================================================
# CONFIG
# =====================================================
NEWS_API_KEY = os.getenv("NEWS_API_KEY")  # OPTIONAL (do not crash)
NEWS_API_URL = "https://newsapi.org/v2/everything"

if not NEWS_API_KEY:
    log.warning("⚠️ NEWS_API_KEY not set → sentiment will fallback to neutral")

# =====================================================
# TF → TTL (seconds)
# =====================================================
TF_NEWS_TTL = {
    "1m": 120,
    "3m": 180,
    "5m": 300,
    "10m": 600,
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "2h": 3600,
    "4h": 7200,
    "1d": 14400,
}

def news_ttl(tf: str) -> int:
    return TF_NEWS_TTL.get(tf, 300)

# =====================================================
# 🔥 FILTER KEYWORDS
# =====================================================
FIN_KEYWORDS = {
    "market", "stock", "stocks", "share", "shares",
    "earnings", "results", "profit", "loss",
    "fiis", "diis", "selling", "buying",
    "inflation", "interest", "rate", "rates"
}

INDIA_KEYWORDS = {
    "india", "indian", "nse", "bse",
    "sensex", "nifty", "rbi", "rupee"
}

INTRADAY_KEYWORDS = {
    "today", "falls", "rises", "slides", "jumps",
    "gains", "loses", "edges", "drops",
    "market wrap", "ends", "session",
    "trade", "trades", "closing", "opening"
}

def is_intraday_market_news(title: str) -> bool:
    t = title.lower()
    return (
        any(k in t for k in FIN_KEYWORDS)
        and any(k in t for k in INDIA_KEYWORDS)
        and any(k in t for k in INTRADAY_KEYWORDS)
    )

# =====================================================
# 📰 CORE FETCHER (SAFE + NON-BLOCKING)
# =====================================================
def fetch_news_by_token(token: int, tf: str, limit: int = 5) -> List[str]:
    """
    Zerodha token → symbol → news headlines
    ✅ Never crashes
    ✅ Returns [] if nothing available
    """

    cache_key = f"news:headlines:{token}:{tf}"
    cached = r.get(cache_key)
    if cached:
        return json.loads(cached)

    symbol = get_symbol_by_token(token)
    if not symbol:
        log.warning("⚠️ No symbol found for token=%s", token)
        r.setex(cache_key, news_ttl(tf), json.dumps([]))
        return []

    # If API key missing → neutral sentiment mode
    if not NEWS_API_KEY:
        r.setex(cache_key, news_ttl(tf), json.dumps([]))
        return []

    query = f"{symbol} OR NSE OR BSE OR Sensex OR Nifty OR Indian stock market"

    params = {
        "q": query,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": 50,
        "apiKey": NEWS_API_KEY,
    }

    try:
        resp = requests.get(NEWS_API_URL, params=params, timeout=5)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        log.warning("⚠️ News fetch failed: %s", e)
        r.setex(cache_key, news_ttl(tf), json.dumps([]))
        return []

    headlines: List[str] = []

    for art in data.get("articles", []):
        title = art.get("title")
        if not title:
            continue

        if is_intraday_market_news(title):
            headlines.append(title)

        if len(headlines) >= limit:
            break

    # Cache result (even empty)
    r.setex(cache_key, news_ttl(tf), json.dumps(headlines))

    log.info(
        "📰 News fetched | token=%s tf=%s count=%s",
        token, tf, len(headlines)
    )

    return headlines

# =====================================================
# LOCAL TEST
# =====================================================
if __name__ == "__main__":
    print(fetch_news_by_token(2953217, "1m"))
