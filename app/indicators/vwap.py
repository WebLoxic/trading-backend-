
#vwap.py 

import redis
from datetime import datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
r = redis.Redis(host="localhost", port=6379, decode_responses=True)

def vwap(token, tf, candle):
    dt = datetime.fromtimestamp(candle["time"], IST)
    session = dt.strftime("%Y%m%d")  # daily reset key

    key = f"vwap:{token}:{tf}:{session}"

    state = r.hgetall(key)
    total_pv = float(state.get("pv", 0))
    total_vol = float(state.get("vol", 0))

    typical_price = (
        candle["high"] + candle["low"] + candle["close"]
    ) / 3

    total_pv += typical_price * candle["volume"]
    total_vol += candle["volume"]

    if total_vol == 0:
        return None

    r.hset(
        key,
        mapping={
            "pv": total_pv,
            "vol": total_vol
        }
    )

    return round(total_pv / total_vol, 2)
