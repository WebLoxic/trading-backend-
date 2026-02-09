

# app/streamer.py
"""
Production-grade market streamer

Responsibilities:
1. Receive FULL raw ticks from Zerodha (KiteTicker)
2. Broadcast RAW ticks to debug/admin WS
3. Broadcast DERIVED (UI-ready) ticks to UI WS
4. Keep raw data immutable (no accidental trimming)

WS endpoints (example):
- /ws/market-raw/{token}  -> FULL RAW tick
- /ws/market-ui/{token}   -> candle + light UI payload
"""

import asyncio
import json
import logging
import time
from typing import Dict, Any, List, Optional
from threading import Lock

from kiteconnect import KiteTicker
from fastapi import WebSocket

logger = logging.getLogger("app.streamer")

# =====================================================
# GLOBAL STATE
# =====================================================
kite_ticker: Optional[KiteTicker] = None
_connected = False

_subscribed_tokens: List[int] = []
_sub_lock = Lock()

_app_event_loop: Optional[asyncio.AbstractEventLoop] = None


def set_event_loop(loop: asyncio.AbstractEventLoop):
    """Call once from FastAPI startup"""
    global _app_event_loop
    _app_event_loop = loop
    logger.info("Streamer event loop registered")


# =====================================================
# THREAD-SAFE SEND HELPER
# =====================================================
def _send_ws(ws: WebSocket, payload: dict):
    if not _app_event_loop:
        return

    text = json.dumps(payload, default=str)
    try:
        asyncio.run_coroutine_threadsafe(ws.send_text(text), _app_event_loop)
    except Exception:
        pass


# =====================================================
# RAW MARKET BROADCASTER (NO MODIFICATION)
# =====================================================
class MarketBroadcaster:
    def __init__(self):
        self.clients: Dict[int, List[WebSocket]] = {}
        self.lock = Lock()

    async def connect(self, token: int, ws: WebSocket):
        await ws.accept()
        with self.lock:
            self.clients.setdefault(token, []).append(ws)
        logger.info("RAW WS connected | token=%s", token)

    def disconnect(self, token: int, ws: WebSocket):
        with self.lock:
            if token in self.clients and ws in self.clients[token]:
                self.clients[token].remove(ws)

    def broadcast(self, tick: Dict[str, Any]):
        """
        tick = FULL RAW Zerodha tick
        """
        token = tick.get("instrument_token")
        if not token:
            return

        payload = {
            "type": "raw_tick",
            "data": tick  # 🔥 FULL JSON, UNTOUCHED
        }

        with self.lock:
            sockets = list(self.clients.get(token, []))

        for ws in sockets:
            _send_ws(ws, payload)


# =====================================================
# UI STREAMER (DERIVED DATA ONLY)
# =====================================================
class UIStreamer:
    def __init__(self):
        self.clients: Dict[int, List[WebSocket]] = {}
        self.current_candle: Dict[int, Dict[str, Any]] = {}
        self.lock = Lock()

    async def connect(self, token: int, ws: WebSocket):
        await ws.accept()
        with self.lock:
            self.clients.setdefault(token, []).append(ws)
        logger.info("UI WS connected | token=%s", token)

    def disconnect(self, token: int, ws: WebSocket):
        with self.lock:
            if token in self.clients and ws in self.clients[token]:
                self.clients[token].remove(ws)

    def broadcast(self, tick: Dict[str, Any]):
        """
        tick = FULL RAW Zerodha tick
        We derive ONLY what UI needs
        """
        token = tick.get("instrument_token")
        price = tick.get("last_price")
        ts_raw = tick.get("exchange_timestamp")

        if token is None or price is None:
            return

        # normalize timestamp
        if hasattr(ts_raw, "timestamp"):
            ts = int(ts_raw.timestamp())
        else:
            ts = int(time.time())

        bucket = ts - (ts % 60)

        candle = self.current_candle.get(token)
        if not candle or candle["bucket"] != bucket:
            candle = {
                "bucket": bucket,
                "open": price,
                "high": price,
                "low": price,
                "close": price,
            }
            self.current_candle[token] = candle
        else:
            candle["high"] = max(candle["high"], price)
            candle["low"] = min(candle["low"], price)
            candle["close"] = price

        payload = {
            "type": "ui_tick",
            "data": {
                "instrument_token": token,
                "price": price,
                "change": tick.get("change"),
                "volume": tick.get("volume_traded"),
                "ohlc": tick.get("ohlc"),
                "candle": {
                    "time": candle["bucket"],
                    "open": candle["open"],
                    "high": candle["high"],
                    "low": candle["low"],
                    "close": candle["close"],
                },
            }
        }

        with self.lock:
            sockets = list(self.clients.get(token, []))

        for ws in sockets:
            _send_ws(ws, payload)


# =====================================================
# SINGLETONS
# =====================================================
market_broadcaster = MarketBroadcaster()
ui_streamer = UIStreamer()

# =====================================================
# ZERODHA CALLBACKS
# =====================================================
def on_connect(ws, response):
    global _connected
    _connected = True
    logger.info("Zerodha WS connected")

    with _sub_lock:
        if _subscribed_tokens:
            kite_ticker.subscribe(_subscribed_tokens)
            kite_ticker.set_mode(kite_ticker.MODE_FULL, _subscribed_tokens)


def on_close(ws, code, reason):
    global _connected
    _connected = False
    logger.info("Zerodha WS closed")


def on_ticks(ws, ticks: List[Dict[str, Any]]):
    """
    ticks = list of FULL RAW Zerodha ticks
    SAME tick goes to both broadcasters
    """
    for tick in ticks:
        market_broadcaster.broadcast(tick)  # RAW
        ui_streamer.broadcast(tick)          # UI


# =====================================================
# CONTROL FUNCTIONS
# =====================================================
def start_websocket(api_key: str, access_token: str):
    global kite_ticker
    if kite_ticker:
        return

    kite_ticker = KiteTicker(api_key, access_token)
    kite_ticker.on_ticks = on_ticks
    kite_ticker.on_connect = on_connect
    kite_ticker.on_close = on_close

    kite_ticker.connect(threaded=True)
    logger.info("Zerodha WebSocket started")


def subscribe(tokens: List[int]):
    global _subscribed_tokens
    with _sub_lock:
        _subscribed_tokens = sorted(set(_subscribed_tokens + tokens))
        if kite_ticker and _connected:
            kite_ticker.subscribe(_subscribed_tokens)
            kite_ticker.set_mode(kite_ticker.MODE_FULL, _subscribed_tokens)
