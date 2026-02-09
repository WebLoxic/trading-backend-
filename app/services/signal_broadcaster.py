

# app/services/signal_broadcaster.py

"""
signal_broadcaster.py
---------------------
In-memory pub/sub broadcaster for strategy signals.

Responsibilities:
- Register WS clients
- Broadcast signal payloads
- Clean subscribe / unsubscribe

Used by:
- StrategyRunner (producer)
- ws_signals_routes.py (consumer)
"""

import asyncio
import logging
from typing import List

log = logging.getLogger("signal.broadcaster")


class SignalBroadcaster:
    def __init__(self):
        self._subscribers: List[asyncio.Queue] = []

    async def subscribe(self) -> asyncio.Queue:
        """
        Register a new subscriber.
        Returns an asyncio.Queue for this client.
        """
        q: asyncio.Queue = asyncio.Queue()
        self._subscribers.append(q)
        log.info("📡 Signal subscriber added | total=%d", len(self._subscribers))
        return q

    def unsubscribe(self, q: asyncio.Queue):
        """
        Remove an existing subscriber.
        """
        if q in self._subscribers:
            self._subscribers.remove(q)
            log.info(
                "📴 Signal subscriber removed | total=%d",
                len(self._subscribers),
            )

    async def broadcast(self, payload: dict):
        """
        Broadcast signal payload to all subscribers.
        """
        if not self._subscribers:
            return

        for q in list(self._subscribers):
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                log.warning("⚠️ Subscriber queue full, dropping signal")


# 🔥 SINGLETON (IMPORTANT)
broadcaster = SignalBroadcaster()
