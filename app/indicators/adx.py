
#adx.py 

import redis

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

def adx(token, tf, candle, period=14):
    h, l, c = candle["high"], candle["low"], candle["close"]

    prev_high = r.get(f"adx:ph:{token}:{tf}")
    prev_low = r.get(f"adx:pl:{token}:{tf}")
    prev_close = r.get(f"adx:pc:{token}:{tf}")

    r.set(f"adx:ph:{token}:{tf}", h)
    r.set(f"adx:pl:{token}:{tf}", l)
    r.set(f"adx:pc:{token}:{tf}", c)

    if prev_high is None:
        return None

    ph, pl, pc = map(float, (prev_high, prev_low, prev_close))

    up = h - ph
    down = pl - l

    plus_dm = max(up, 0) if up > down else 0
    minus_dm = max(down, 0) if down > up else 0

    tr = max(h - l, abs(h - pc), abs(l - pc))

    # store rolling values
    r.rpush(f"adx:tr:{token}:{tf}", tr)
    r.rpush(f"adx:pdm:{token}:{tf}", plus_dm)
    r.rpush(f"adx:mdm:{token}:{tf}", minus_dm)

    r.ltrim(f"adx:tr:{token}:{tf}", -period, -1)
    r.ltrim(f"adx:pdm:{token}:{tf}", -period, -1)
    r.ltrim(f"adx:mdm:{token}:{tf}", -period, -1)

    trs = list(map(float, r.lrange(f"adx:tr:{token}:{tf}", 0, -1)))
    p_dm = list(map(float, r.lrange(f"adx:pdm:{token}:{tf}", 0, -1)))
    m_dm = list(map(float, r.lrange(f"adx:mdm:{token}:{tf}", 0, -1)))

    if len(trs) < period:
        return None

    atr = sum(trs) / period
    plus_di = (sum(p_dm) / atr) * 100
    minus_di = (sum(m_dm) / atr) * 100

    dx = abs(plus_di - minus_di) / (plus_di + minus_di) * 100

    # smooth ADX
    prev_adx = r.get(f"adx:last:{token}:{tf}")
    adx_val = dx if prev_adx is None else (float(prev_adx) * (period - 1) + dx) / period

    r.set(f"adx:last:{token}:{tf}", adx_val)

    return {
        "adx": round(adx_val, 2),
        "+di": round(plus_di, 2),
        "-di": round(minus_di, 2),
    }
