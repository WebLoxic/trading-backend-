# app/indicators/ema.py

import redis

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

# -------------------------------------------------
# EMA series (FOR GRAPH)
# -------------------------------------------------
def ema_series(candles, period=20):
    if len(candles) < period:
        return None

    closes = [c["close"] for c in candles[-period:]]
    k = 2 / (period + 1)

    ema = closes[0]
    for price in closes[1:]:
        ema = price * k + ema * (1 - k)

    return round(ema, 4)


# -------------------------------------------------
# EMA crossover strategy (SIGNAL)
# -------------------------------------------------
def run_ema_crossover(token: int, tf: str, candle: dict):
    close = candle["close"]
    time = candle["time"]

    def update(period):
        key = f"ema:last:{token}:{tf}:{period}"
        prev = r.get(key)
        prev = float(prev) if prev else close
        k = 2 / (period + 1)
        val = close * k + prev * (1 - k)
        r.set(key, round(val, 4))
        return val

    ema9_prev = r.get(f"ema:last:{token}:{tf}:9")
    ema20_prev = r.get(f"ema:last:{token}:{tf}:20")

    ema9 = update(9)
    ema20 = update(20)
    ema50 = update(50)

    ema9_prev = float(ema9_prev) if ema9_prev else None
    ema20_prev = float(ema20_prev) if ema20_prev else None

    signal = None
    if ema9_prev and ema20_prev:
        if ema9_prev < ema20_prev and ema9 > ema20:
            signal = "BUY"
        elif ema9_prev > ema20_prev and ema9 < ema20:
            signal = "SELL"

    if signal == "BUY" and ema20 < ema50:
        signal = None
    if signal == "SELL" and ema20 > ema50:
        signal = None

    if signal:
        r.publish(
            f"indicator:{token}:{tf}:ema_crossover",
            {
                "time": time,
                "ema_9": ema9,
                "ema_20": ema20,
                "ema_50": ema50,
                "signal": signal,
            }.__str__()
        )
