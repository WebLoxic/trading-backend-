import redis
import time
import json

r = redis.Redis(decode_responses=True)

def position_key(symbol):
    return f"position:{symbol}"


def has_open_position(symbol):
    return r.exists(position_key(symbol))


def save_position(symbol, side, qty, price):
    r.set(
        position_key(symbol),
        json.dumps({
            "side": side,
            "qty": qty,
            "price": price,
            "time": int(time.time())
        })
    )


def clear_position(symbol):
    r.delete(position_key(symbol))
