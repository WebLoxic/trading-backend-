
#bollinger.py 

import math
import redis

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

def bollinger(token, tf, candle, period=20, std_mult=2):
    key = f"bb:closes:{token}:{tf}"

    # push latest close
    r.rpush(key, candle["close"])
    r.ltrim(key, -period, -1)

    closes = list(map(float, r.lrange(key, 0, -1)))
    if len(closes) < period:
        return None

    mean = sum(closes) / period
    variance = sum((x - mean) ** 2 for x in closes) / period
    std = math.sqrt(variance)

    return {
        "middle": round(mean, 2),
        "upper": round(mean + std_mult * std, 2),
        "lower": round(mean - std_mult * std, 2)
    }
