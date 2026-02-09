# app/services/risk_engine.py

import math
import logging

log = logging.getLogger("risk_engine")

# ===========================
# CONFIG (PRODUCTION SAFE)
# ===========================
RISK_PER_TRADE = 0.01        # 1% capital risk
MAX_SL_ATR = 3.0             # SL max = 3 x ATR
RR_RATIO = 2.0               # Risk : Reward = 1 : 2
MIN_PROB = 0.6               # AI confidence threshold

# ===========================
# CORE RISK ENGINE
# ===========================
def calculate_trade(
    *,
    capital: float,
    price: float,
    side: str,                 # BUY or SELL
    atr: float,
    ai_prob: float,
    lot_size: int = 1
):
    """
    Returns full trade plan:
    SL, TP, Quantity, Risk
    """

    # ---------------------------
    # 1️⃣ CONFIDENCE CHECK
    # ---------------------------
    if ai_prob < MIN_PROB:
        return None

    if atr <= 0:
        return None

    # ---------------------------
    # 2️⃣ STOP LOSS (ATR BASED)
    # ---------------------------
    sl_distance = min(atr * 1.5, atr * MAX_SL_ATR)

    if side == "BUY":
        stop_loss = price - sl_distance
        take_profit = price + sl_distance * RR_RATIO
    else:
        stop_loss = price + sl_distance
        take_profit = price - sl_distance * RR_RATIO

    # ---------------------------
    # 3️⃣ POSITION SIZE
    # ---------------------------
    risk_amount = capital * RISK_PER_TRADE

    qty = risk_amount / abs(price - stop_loss)

    qty = math.floor(qty / lot_size) * lot_size
    if qty <= 0:
        return None

    # ---------------------------
    # 4️⃣ FINAL PAYLOAD
    # ---------------------------
    trade = {
        "side": side,
        "entry": round(price, 2),
        "stop_loss": round(stop_loss, 2),
        "take_profit": round(take_profit, 2),
        "quantity": qty,
        "risk_amount": round(risk_amount, 2),
        "rr": RR_RATIO,
    }

    log.info(
        "🛡️ RISK | %s | entry=%s SL=%s TP=%s qty=%s",
        side, trade["entry"], trade["stop_loss"],
        trade["take_profit"], qty
    )

    return trade
