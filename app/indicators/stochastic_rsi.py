
#stochastic_rsi.py 

import redis
from app.indicators.rsi import rsi

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

def stochastic_rsi(token, tf, candle, period=14):
    # store candle closes
    r.rpush(f"srsi:candles:{token}:{tf}", candle)
    r.ltrim(f"srsi:candles:{token}:{tf}", -period*3, -1)

    candles = [eval(c) if isinstance(c, str) else c
               for c in r.lrange(f"srsi:candles:{token}:{tf}", 0, -1)]

    rsi_val = rsi(candles, period)
    if rsi_val is None:
        return None

    # store RSI history
    r.rpush(f"srsi:rsi:{token}:{tf}", rsi_val)
    r.ltrim(f"srsi:rsi:{token}:{tf}", -period, -1)

    rsi_vals = list(map(float, r.lrange(f"srsi:rsi:{token}:{tf}", 0, -1)))
    if len(rsi_vals) < period:
        return None

    min_rsi = min(rsi_vals)
    max_rsi = max(rsi_vals)

    if max_rsi == min_rsi:
        return 0

    stoch = (rsi_vals[-1] - min_rsi) / (max_rsi - min_rsi)
    return round(stoch * 100, 2)
