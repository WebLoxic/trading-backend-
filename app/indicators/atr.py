
#atr.py 

import redis

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

def atr(token, tf, candle, period=14):
    key = f"atr:last:{token}:{tf}"

    prev_atr = r.get(key)

    h = candle["high"]
    l = candle["low"]
    pc = candle.get("prev_close", candle["close"])

    tr = max(
        h - l,
        abs(h - pc),
        abs(l - pc)
    )

    if prev_atr is None:
        atr_val = tr
    else:
        atr_val = ((float(prev_atr) * (period - 1)) + tr) / period

    r.set(key, atr_val)
    return round(atr_val, 4)
