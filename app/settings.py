

#settings.py

import os

# ===============================
# ZERODHA KEYS
# ===============================
KITE_API_KEY = os.getenv("KITE_API_KEY")
KITE_API_SECRET = os.getenv("KITE_API_SECRET")

# ===============================
# TRADE MODE
# ===============================
TRADE_MODE = os.getenv("TRADE_MODE", "PAPER")

if TRADE_MODE == "LIVE":
    if not KITE_API_KEY or not KITE_API_SECRET:
        raise RuntimeError("❌ Zerodha keys required for LIVE mode")

# ===============================
# ZERODHA BASE URL (NEW ✅)
# ===============================
ZERODHA_BASE_URL = os.getenv(
    "ZERODHA_BASE_URL",
    "https://kite.zerodha.com"
)
