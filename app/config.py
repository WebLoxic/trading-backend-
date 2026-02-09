
# config.py

import os
from dotenv import load_dotenv

load_dotenv()

# -----------------------------
# Kite
# -----------------------------
KITE_API_KEY = os.getenv("KITE_API_KEY", "")
KITE_API_SECRET = os.getenv("KITE_API_SECRET", "")
KITE_REDIRECT_URL = os.getenv("KITE_REDIRECT_URL", "http://localhost:5173/")
TOKEN_FILE = os.getenv("TOKEN_FILE", "app/storage/kite_token.json")

# -----------------------------
# Trading settings
# -----------------------------
DEFAULT_QUANTITY = int(os.getenv("DEFAULT_QUANTITY", "1"))
DEFAULT_PRODUCT = os.getenv("DEFAULT_PRODUCT", "MIS")
DEFAULT_ORDER_TYPE = os.getenv("DEFAULT_ORDER_TYPE", "MARKET")

# -----------------------------
# Razorpay
# 🔥 ADD THIS
# -----------------------------

# Razorpay
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "")

# RAZORPAY_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")
