
#market_cache.py 

import time
from threading import Lock

class MarketCache:
    def __init__(self):
        self._data = {}
        self._lock = Lock()

    def update(self, token: int, payload: dict):
        with self._lock:
            self._data[token] = {
                **payload,
                "_ts": time.time()
            }

    def get(self, token: int):
        with self._lock:
            return self._data.get(token)

    def is_fresh(self, token: int, ttl: int = 3):
        data = self.get(token)
        if not data:
            return False
        return (time.time() - data["_ts"]) <= ttl


market_cache = MarketCache()
