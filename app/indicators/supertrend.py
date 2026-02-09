
#supertrend.py 

import redis
from app.indicators.atr import atr

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

def supertrend(token, tf, candle, period=10, multiplier=3):
    state_key = f"supertrend:state:{token}:{tf}"

    state = r.hgetall(state_key)
    prev_upper = float(state["upper"]) if "upper" in state else None
    prev_lower = float(state["lower"]) if "lower" in state else None
    prev_trend = state.get("trend", "UP")

    atr_val = atr(token, tf, candle, period)
    if atr_val is None:
        return None

    hl2 = (candle["high"] + candle["low"]) / 2
    basic_upper = hl2 + multiplier * atr_val
    basic_lower = hl2 - multiplier * atr_val

    final_upper = (
        basic_upper if prev_upper is None or basic_upper < prev_upper else prev_upper
    )
    final_lower = (
        basic_lower if prev_lower is None or basic_lower > prev_lower else prev_lower
    )

    if prev_trend == "UP" and candle["close"] < final_lower:
        trend = "DOWN"
    elif prev_trend == "DOWN" and candle["close"] > final_upper:
        trend = "UP"
    else:
        trend = prev_trend

    r.hset(
        state_key,
        mapping={
            "upper": final_upper,
            "lower": final_lower,
            "trend": trend,
        }
    )

    return {
        "trend": trend,
        "value": round(final_lower if trend == "UP" else final_upper, 2)
    }
