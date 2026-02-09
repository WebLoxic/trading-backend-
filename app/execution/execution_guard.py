import redis

r = redis.Redis(decode_responses=True)

def trade_lock(symbol, tf):
    return f"trade_lock:{symbol}:{tf}"


def is_locked(symbol, tf):
    return r.exists(trade_lock(symbol, tf))


def lock_trade(symbol, tf, ttl=60):
    r.setex(trade_lock(symbol, tf), ttl, 1)
