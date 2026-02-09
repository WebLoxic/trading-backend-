
#ichimoku.py 

import redis

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

def ichimoku(token, tf, candle):
    high = candle["high"]
    low = candle["low"]
    close = candle["close"]

    def push_and_calc(key, period):
        r.rpush(key, high)
        r.rpush(key + ":low", low)
        r.ltrim(key, -period, -1)
        r.ltrim(key + ":low", -period, -1)

        highs = list(map(float, r.lrange(key, 0, -1)))
        lows = list(map(float, r.lrange(key + ":low", 0, -1)))

        if len(highs) < period:
            return None
        return (max(highs) + min(lows)) / 2

    tenkan = push_and_calc(f"ichimoku:9:{token}:{tf}", 9)
    kijun = push_and_calc(f"ichimoku:26:{token}:{tf}", 26)
    senkou_b = push_and_calc(f"ichimoku:52:{token}:{tf}", 52)

    if tenkan is None or kijun is None or senkou_b is None:
        return None

    senkou_a = (tenkan + kijun) / 2

    # chikou = close (26 candles back) – optional
    return {
        "tenkan": round(tenkan, 2),
        "kijun": round(kijun, 2),
        "senkou_a": round(senkou_a, 2),
        "senkou_b": round(senkou_b, 2),
    }
