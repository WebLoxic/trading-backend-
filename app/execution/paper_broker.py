import time
import uuid

def place_order(symbol, side, qty, price):
    """
    Fake broker fill at LTP
    """
    return {
        "order_id": f"PAPER-{uuid.uuid4().hex[:8]}",
        "symbol": symbol,
        "side": side,
        "qty": qty,
        "price": price,
        "status": "FILLED",
        "filled_at": int(time.time())
    }
