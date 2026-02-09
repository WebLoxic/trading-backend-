

# # app/market_ws.py

# import asyncio
# import json
# import logging
# from datetime import datetime
# from zoneinfo import ZoneInfo

# from kiteconnect import KiteTicker

# log = logging.getLogger("market_ws")

# IST = ZoneInfo("Asia/Kolkata")
# UTC = ZoneInfo("UTC")


# class MarketWebSocket:
#     def __init__(
#         self,
#         api_key: str,
#         access_token: str,
#         broadcaster,
#         redis_client,
#         loop
#     ):
#         self.broadcaster = broadcaster
#         self.redis = redis_client
#         self.loop = loop

#         self.subscribed_tokens = set()
#         self.ws_ready = False

#         # Zerodha WebSocket
#         self.ticker = KiteTicker(api_key, access_token)
#         self.ticker.on_connect = self.on_connect
#         self.ticker.on_ticks = self.on_ticks
#         self.ticker.on_close = self.on_close
#         self.ticker.on_error = self.on_error

#         print("✅ MarketWebSocket initialized")

#     # ==================================================
#     # START WS
#     # ==================================================
#     def start(self):
#         print("🟢 Starting Zerodha Market WebSocket")
#         self.ticker.connect(threaded=True)

#     # ==================================================
#     # CONNECT
#     # ==================================================
#     def on_connect(self, ws, response):
#         self.ws_ready = True
#         print("🟢 Zerodha WS connected")

#         if self.subscribed_tokens:
#             tokens = list(self.subscribed_tokens)
#             self.ticker.subscribe(tokens)
#             self.ticker.set_mode(self.ticker.MODE_FULL, tokens)

#     # ==================================================
#     # CLOSE / ERROR
#     # ==================================================
#     def on_close(self, ws, code, reason):
#         self.ws_ready = False
#         print(f"🔴 Zerodha WS closed: {code} | {reason}")

#     def on_error(self, ws, code, reason):
#         print(f"❌ Zerodha WS error: {code} | {reason}")

#     # ==================================================
#     # SUBSCRIBE / UNSUBSCRIBE
#     # ==================================================
#     def subscribe(self, token: int):
#         token = int(token)
#         if token in self.subscribed_tokens:
#             return

#         self.subscribed_tokens.add(token)
#         print(f"🧲 SUBSCRIBE TOKEN: {token}")

#         if self.ws_ready:
#             self.ticker.subscribe([token])
#             self.ticker.set_mode(self.ticker.MODE_FULL, [token])

#     def unsubscribe(self, token: int):
#         token = int(token)
#         self.subscribed_tokens.discard(token)

#         if self.ws_ready:
#             self.ticker.unsubscribe([token])

#     # ==================================================
#     # SERIALIZATION
#     # ==================================================
#     def _serialize_value(self, v):
#         if isinstance(v, datetime):
#             return v.astimezone(IST).isoformat()
#         return v

#     def serialize_tick(self, tick: dict) -> dict:
#         """
#         Convert Zerodha raw tick to JSON-safe dict
#         """
#         safe = {}
#         for k, v in tick.items():
#             if isinstance(v, dict):
#                 safe[k] = {
#                     kk: self._serialize_value(vv)
#                     for kk, vv in v.items()
#                 }
#             else:
#                 safe[k] = self._serialize_value(v)
#         return safe

#     # ==================================================
#     # CORE: ON TICKS
#     # ==================================================
#     def on_ticks(self, ws, ticks):
#         if not ticks:
#             return

#         for raw_tick in ticks:
#             try:
#                 safe_tick = self.serialize_tick(raw_tick)

#                 # 🔥 FULL LIVE TICK JSON (BACKEND CONSOLE)
#                 print("🔥 LIVE FULL TICK JSON:")
#                 print(json.dumps(safe_tick, indent=2, ensure_ascii=False))

#                 # ---------------------------------
#                 # 1️⃣ UI → FULL JSON
#                 # ---------------------------------
#                 asyncio.run_coroutine_threadsafe(
#                     self.broadcaster.broadcast_tick(safe_tick),
#                     self.loop
#                 )

#                 # ---------------------------------
#                 # 2️⃣ REDIS → STREAM (CANDLE INPUT)
#                 # ---------------------------------
#                 exch_ts = safe_tick.get("exchange_timestamp")
#                 token = safe_tick.get("instrument_token")
#                 price = safe_tick.get("last_price")

#                 if not exch_ts or token is None or price is None:
#                     continue

#                 epoch_ts = int(
#                     datetime.fromisoformat(exch_ts)
#                     .astimezone(UTC)
#                     .timestamp()
#                 )

#                 self.redis.xadd(
#                     f"tick_stream:{token}",
#                     {
#                         "ts": epoch_ts,
#                         "price": price,
#                         "volume": safe_tick.get("volume_traded", 0)
#                     }
#                 )

#             except Exception as e:
#                 print("❌ on_ticks error:", e)








# # app/market_ws.py

# import asyncio
# import json
# import logging
# from datetime import datetime
# from zoneinfo import ZoneInfo

# from kiteconnect import KiteTicker

# log = logging.getLogger("market_ws")

# IST = ZoneInfo("Asia/Kolkata")


# class MarketWebSocket:
#     def __init__(
#         self,
#         api_key: str,
#         access_token: str,
#         broadcaster,
#         redis_client,
#         loop
#     ):
#         self.broadcaster = broadcaster
#         self.redis = redis_client
#         self.loop = loop

#         self.subscribed_tokens = set()
#         self.ws_ready = False

#         # Zerodha WebSocket
#         self.ticker = KiteTicker(api_key, access_token)
#         self.ticker.on_connect = self.on_connect
#         self.ticker.on_ticks = self.on_ticks
#         self.ticker.on_close = self.on_close
#         self.ticker.on_error = self.on_error

#         log.info("✅ MarketWebSocket initialized")

#     # ==================================================
#     # START WS
#     # ==================================================
#     def start(self):
#         log.info("🟢 Starting Zerodha Market WebSocket")
#         self.ticker.connect(threaded=True)

#     # ==================================================
#     # CONNECT
#     # ==================================================
#     def on_connect(self, ws, response):
#         self.ws_ready = True
#         log.info("🟢 Zerodha WS connected")

#         if self.subscribed_tokens:
#             tokens = list(self.subscribed_tokens)
#             self.ticker.subscribe(tokens)
#             self.ticker.set_mode(self.ticker.MODE_FULL, tokens)

#     # ==================================================
#     # CLOSE / ERROR
#     # ==================================================
#     def on_close(self, ws, code, reason):
#         self.ws_ready = False
#         log.warning(f"🔴 Zerodha WS closed: {code} | {reason}")

#     def on_error(self, ws, code, reason):
#         log.error(f"❌ Zerodha WS error: {code} | {reason}")

#     # ==================================================
#     # SUBSCRIBE / UNSUBSCRIBE
#     # ==================================================
#     def subscribe(self, token: int):
#         token = int(token)
#         if token in self.subscribed_tokens:
#             return

#         self.subscribed_tokens.add(token)
#         log.info(f"🧲 SUBSCRIBE TOKEN: {token}")

#         if self.ws_ready:
#             self.ticker.subscribe([token])
#             self.ticker.set_mode(self.ticker.MODE_FULL, [token])

#     def unsubscribe(self, token: int):
#         token = int(token)
#         self.subscribed_tokens.discard(token)

#         if self.ws_ready:
#             self.ticker.unsubscribe([token])

#     # ==================================================
#     # SERIALIZATION
#     # ==================================================
#     def _serialize_value(self, v):
#         if isinstance(v, datetime):
#             return v.astimezone(IST).isoformat()
#         return v

#     def serialize_tick(self, tick: dict) -> dict:
#         """
#         Convert Zerodha raw tick to JSON-safe dict
#         """
#         safe = {}
#         for k, v in tick.items():
#             if isinstance(v, dict):
#                 safe[k] = {
#                     kk: self._serialize_value(vv)
#                     for kk, vv in v.items()
#                 }
#             else:
#                 safe[k] = self._serialize_value(v)
#         return safe

#     # ==================================================
#     # CORE: ON TICKS
#     # ==================================================
#     def on_ticks(self, ws, ticks):
#         if not ticks:
#             return

#         # 🔥 batch info
#         log.info(f"🔥 LIVE MARKET TICK BATCH | count={len(ticks)}")

#         for raw_tick in ticks:
#             try:
#                 safe_tick = self.serialize_tick(raw_tick)

#                 # 🔥 FULL LIVE TICK JSON (BACKEND LOG)
#                 log.info("🔥 LIVE FULL TICK JSON:\n%s",
#                          json.dumps(safe_tick, indent=2, ensure_ascii=False))

#                 # ---------------------------------
#                 # 1️⃣ UI → FULL JSON (NO DATA LOSS)
#                 # ---------------------------------
#                 asyncio.run_coroutine_threadsafe(
#                     self.broadcaster.broadcast_tick(safe_tick),
#                     self.loop
#                 )

#                 # ---------------------------------
#                 # 2️⃣ REDIS → STREAM (CANDLE INPUT)
#                 # ---------------------------------
#                 exch_ts = safe_tick.get("exchange_timestamp")
#                 token = safe_tick.get("instrument_token")
#                 price = safe_tick.get("last_price")

#                 if not exch_ts or token is None or price is None:
#                     continue

#                 # ✅ CORRECT TIME HANDLING
#                 # Zerodha timestamp is already IST with offset
#                 epoch_ts = int(
#                     datetime.fromisoformat(exch_ts).timestamp()
#                 )

#                 self.redis.xadd(
#                     f"tick_stream:{token}",
#                     {
#                         "ts": epoch_ts,
#                         "price": price,
#                         "volume": safe_tick.get("volume_traded", 0)
#                     }
#                 )

#             except Exception as e:
#                 log.exception(f"❌ on_ticks processing error: {e}")






# # app/market_ws.py

# import asyncio
# import json
# import logging
# from datetime import datetime
# from zoneinfo import ZoneInfo

# from kiteconnect import KiteTicker

# log = logging.getLogger("market_ws")

# IST = ZoneInfo("Asia/Kolkata")


# class MarketWebSocket:
#     def __init__(
#         self,
#         api_key: str,
#         access_token: str,
#         broadcaster,
#         redis_client,
#         loop
#     ):
#         self.broadcaster = broadcaster
#         self.redis = redis_client
#         self.loop = loop

#         self.subscribed_tokens = set()
#         self.ws_ready = False

#         # Zerodha WebSocket
#         self.ticker = KiteTicker(api_key, access_token)
#         self.ticker.on_connect = self.on_connect
#         self.ticker.on_ticks = self.on_ticks
#         self.ticker.on_close = self.on_close
#         self.ticker.on_error = self.on_error

#         log.info("✅ MarketWebSocket initialized")

#     # ==================================================
#     # START WS
#     # ==================================================
#     def start(self):
#         log.info("🟢 Starting Zerodha Market WebSocket")
#         self.ticker.connect(threaded=True)

#     # ==================================================
#     # CONNECT
#     # ==================================================
#     def on_connect(self, ws, response):
#         self.ws_ready = True
#         log.info("🟢 Zerodha WS connected")

#         if self.subscribed_tokens:
#             tokens = list(self.subscribed_tokens)
#             self.ticker.subscribe(tokens)
#             self.ticker.set_mode(self.ticker.MODE_FULL, tokens)

#     # ==================================================
#     # CLOSE / ERROR
#     # ==================================================
#     def on_close(self, ws, code, reason):
#         self.ws_ready = False
#         log.warning(f"🔴 Zerodha WS closed: {code} | {reason}")

#     def on_error(self, ws, code, reason):
#         log.error(f"❌ Zerodha WS error: {code} | {reason}")

#     # ==================================================
#     # SUBSCRIBE / UNSUBSCRIBE
#     # ==================================================
#     def subscribe(self, token: int):
#         token = int(token)
#         if token in self.subscribed_tokens:
#             return

#         self.subscribed_tokens.add(token)
#         log.info(f"🧲 SUBSCRIBE TOKEN: {token}")

#         if self.ws_ready:
#             self.ticker.subscribe([token])
#             self.ticker.set_mode(self.ticker.MODE_FULL, [token])

#     def unsubscribe(self, token: int):
#         token = int(token)
#         self.subscribed_tokens.discard(token)

#         if self.ws_ready:
#             self.ticker.unsubscribe([token])

#     # ==================================================
#     # SERIALIZATION
#     # ==================================================
#     def _serialize_value(self, v):
#         if isinstance(v, datetime):
#             return v.astimezone(IST).isoformat()
#         return v

#     def serialize_tick(self, tick: dict) -> dict:
#         """
#         Convert Zerodha raw tick to JSON-safe dict
#         """
#         safe = {}
#         for k, v in tick.items():
#             if isinstance(v, dict):
#                 safe[k] = {
#                     kk: self._serialize_value(vv)
#                     for kk, vv in v.items()
#                 }
#             else:
#                 safe[k] = self._serialize_value(v)
#         return safe

#     # ==================================================
#     # CORE: ON TICKS
#     # ==================================================
#     def on_ticks(self, ws, ticks):
#         if not ticks:
#             return

#         log.info(f"🔥 LIVE MARKET TICK BATCH | count={len(ticks)}")

#         for raw_tick in ticks:
#             try:
#                 safe_tick = self.serialize_tick(raw_tick)

#                 # ---------------------------------
#                 # 1️⃣ UI → FULL JSON
#                 # ---------------------------------
#                 asyncio.run_coroutine_threadsafe(
#                     self.broadcaster.broadcast_tick(safe_tick),
#                     self.loop
#                 )

#                 # ---------------------------------
#                 # 2️⃣ EXTRACT CORE FIELDS
#                 # ---------------------------------
#                 exch_ts = safe_tick.get("exchange_timestamp")
#                 token = safe_tick.get("instrument_token")
#                 price = safe_tick.get("last_price")

#                 if not exch_ts or token is None or price is None:
#                     continue

#                 # ---------------------------------
#                 # 🔥 NEW: SAVE LTP (LATEST PRICE)
#                 # ---------------------------------
#                 self.redis.set(
#                     f"ltp:{token}",
#                     price,
#                     ex=5  # TTL 5 sec (auto expire if feed dies)
#                 )

#                 # ---------------------------------
#                 # 3️⃣ REDIS STREAM → CANDLES
#                 # ---------------------------------
#                 epoch_ts = int(
#                     datetime.fromisoformat(exch_ts).timestamp()
#                 )

#                 self.redis.xadd(
#                     f"tick_stream:{token}",
#                     {
#                         "ts": epoch_ts,
#                         "price": price,
#                         "volume": safe_tick.get("volume_traded", 0)
#                     }
#                 )

#             except Exception as e:
#                 log.exception(f"❌ on_ticks processing error: {e}")


















# app/market_ws.py

import asyncio
import json
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from kiteconnect import KiteTicker

log = logging.getLogger("market_ws")

IST = ZoneInfo("Asia/Kolkata")


class MarketWebSocket:
    def __init__(
        self,
        api_key: str,
        access_token: str,
        broadcaster,
        redis_client,
        loop
    ):
        self.broadcaster = broadcaster
        self.redis = redis_client
        self.loop = loop

        self.subscribed_tokens = set()
        self.ws_ready = False

        # 🔹 Zerodha WebSocket
        self.ticker = KiteTicker(api_key, access_token)
        self.ticker.on_connect = self.on_connect
        self.ticker.on_ticks = self.on_ticks
        self.ticker.on_close = self.on_close
        self.ticker.on_error = self.on_error

        log.info("✅ MarketWebSocket initialized")

    # ==================================================
    # START WS
    # ==================================================
    def start(self):
        log.info("🟢 Starting Zerodha Market WebSocket")
        self.ticker.connect(threaded=True)

    # ==================================================
    # CONNECT
    # ==================================================
    def on_connect(self, ws, response):
        self.ws_ready = True
        log.info("🟢 Zerodha WS connected")

        if self.subscribed_tokens:
            tokens = list(self.subscribed_tokens)
            self.ticker.subscribe(tokens)
            self.ticker.set_mode(self.ticker.MODE_FULL, tokens)
            log.info(f"📡 Resubscribed tokens: {tokens}")

    # ==================================================
    # CLOSE / ERROR
    # ==================================================
    def on_close(self, ws, code, reason):
        self.ws_ready = False
        log.warning(f"🔴 Zerodha WS closed | code={code} reason={reason}")

    def on_error(self, ws, code, reason):
        log.error(f"❌ Zerodha WS error | code={code} reason={reason}")

    # ==================================================
    # SUBSCRIBE / UNSUBSCRIBE
    # ==================================================
    def subscribe(self, token: int):
        token = int(token)
        if token in self.subscribed_tokens:
            return

        self.subscribed_tokens.add(token)
        log.info(f"🧲 SUBSCRIBE TOKEN: {token}")

        if self.ws_ready:
            self.ticker.subscribe([token])
            self.ticker.set_mode(self.ticker.MODE_FULL, [token])

    def unsubscribe(self, token: int):
        token = int(token)
        self.subscribed_tokens.discard(token)

        if self.ws_ready:
            self.ticker.unsubscribe([token])
            log.info(f"🚫 UNSUBSCRIBE TOKEN: {token}")

    # ==================================================
    # SERIALIZATION
    # ==================================================
    def _serialize_value(self, v):
        if isinstance(v, datetime):
            return v.astimezone(IST).isoformat()
        return v

    def serialize_tick(self, tick: dict) -> dict:
        """
        Convert Zerodha raw tick → JSON-safe dict
        """
        safe = {}
        for k, v in tick.items():
            if isinstance(v, dict):
                safe[k] = {
                    kk: self._serialize_value(vv)
                    for kk, vv in v.items()
                }
            elif isinstance(v, list):
                safe[k] = [
                    {
                        kk: self._serialize_value(vv)
                        for kk, vv in item.items()
                    }
                    if isinstance(item, dict) else item
                    for item in v
                ]
            else:
                safe[k] = self._serialize_value(v)
        return safe

    # ==================================================
    # CORE: ON TICKS
    # ==================================================
    def on_ticks(self, ws, ticks):
        if not ticks:
            return

        log.info(f"🔥 LIVE MARKET TICK BATCH | count={len(ticks)}")

        for raw_tick in ticks:
            try:
                # ---------------------------------
                # ✅ FULL SERIALIZED TICK
                # ---------------------------------
                safe_tick = self.serialize_tick(raw_tick)

                # ---------------------------------
                # 🔥 FULL JSON LOG (EVERY TICK)
                # ---------------------------------
                log.info(
                    "📈 LIVE TICK FULL JSON:\n%s",
                    json.dumps(safe_tick, indent=2, default=str)
                )

                # ---------------------------------
                # 1️⃣ UI BROADCAST (FULL JSON)
                # ---------------------------------
                asyncio.run_coroutine_threadsafe(
                    self.broadcaster.broadcast_tick(safe_tick),
                    self.loop
                )

                # ---------------------------------
                # 2️⃣ CORE FIELDS
                # ---------------------------------
                token = safe_tick.get("instrument_token")
                price = safe_tick.get("last_price")
                exch_ts = safe_tick.get("exchange_timestamp")

                if token is None or price is None or exch_ts is None:
                    continue

                # ---------------------------------
                # 🔥 SAVE LTP (ORDER EXECUTION USE)
                # ---------------------------------
                self.redis.set(
                    f"ltp:{token}",
                    price,
                    ex=5
                )

                # ---------------------------------
                # 3️⃣ REDIS STREAM (CANDLE ENGINE)
                # ---------------------------------
                epoch_ts = int(
                    datetime.fromisoformat(exch_ts).timestamp()
                )

                self.redis.xadd(
                    f"tick_stream:{token}",
                    {
                        "ts": epoch_ts,
                        "price": price,
                        "volume": safe_tick.get("volume_traded", 0)
                    }
                )

            except Exception as e:
                log.exception(f"❌ on_ticks error: {e}")





















# # app/market_ws.py

# import asyncio
# import json
# import logging
# from datetime import datetime
# from zoneinfo import ZoneInfo

# from kiteconnect import KiteTicker

# # 🔥 NEW IMPORTS (PnL)
# from app.services.pnl_pusher import LivePnLPusher
# from app.api.positions_ws_routes import position_broadcaster

# log = logging.getLogger("market_ws")

# IST = ZoneInfo("Asia/Kolkata")


# class MarketWebSocket:
#     def __init__(
#         self,
#         api_key: str,
#         access_token: str,
#         broadcaster,
#         redis_client,
#         loop
#     ):
#         self.broadcaster = broadcaster
#         self.redis = redis_client
#         self.loop = loop

#         self.subscribed_tokens = set()
#         self.ws_ready = False

#         # 🔥 PnL PUSHER (ONE INSTANCE)
#         self.pnl_pusher = LivePnLPusher(
#             position_broadcaster,
#             self.redis,
#             self.loop
#         )

#         # Zerodha WebSocket
#         self.ticker = KiteTicker(api_key, access_token)
#         self.ticker.on_connect = self.on_connect
#         self.ticker.on_ticks = self.on_ticks
#         self.ticker.on_close = self.on_close
#         self.ticker.on_error = self.on_error

#         log.info("✅ MarketWebSocket initialized")

#     # ==================================================
#     # START WS
#     # ==================================================
#     def start(self):
#         log.info("🟢 Starting Zerodha Market WebSocket")
#         self.ticker.connect(threaded=True)

#     # ==================================================
#     # CONNECT
#     # ==================================================
#     def on_connect(self, ws, response):
#         self.ws_ready = True
#         log.info("🟢 Zerodha WS connected")

#         if self.subscribed_tokens:
#             tokens = list(self.subscribed_tokens)
#             self.ticker.subscribe(tokens)
#             self.ticker.set_mode(self.ticker.MODE_FULL, tokens)

#     # ==================================================
#     # CLOSE / ERROR
#     # ==================================================
#     def on_close(self, ws, code, reason):
#         self.ws_ready = False
#         log.warning(f"🔴 Zerodha WS closed: {code} | {reason}")

#     def on_error(self, ws, code, reason):
#         log.error(f"❌ Zerodha WS error: {code} | {reason}")

#     # ==================================================
#     # SUBSCRIBE / UNSUBSCRIBE
#     # ==================================================
#     def subscribe(self, token: int):
#         token = int(token)
#         if token in self.subscribed_tokens:
#             return

#         self.subscribed_tokens.add(token)
#         log.info(f"🧲 SUBSCRIBE TOKEN: {token}")

#         if self.ws_ready:
#             self.ticker.subscribe([token])
#             self.ticker.set_mode(self.ticker.MODE_FULL, [token])

#     def unsubscribe(self, token: int):
#         token = int(token)
#         self.subscribed_tokens.discard(token)

#         if self.ws_ready:
#             self.ticker.unsubscribe([token])

#     # ==================================================
#     # SERIALIZATION
#     # ==================================================
#     def _serialize_value(self, v):
#         if isinstance(v, datetime):
#             return v.astimezone(IST).isoformat()
#         return v

#     def serialize_tick(self, tick: dict) -> dict:
#         """
#         Convert Zerodha raw tick to JSON-safe dict
#         """
#         safe = {}
#         for k, v in tick.items():
#             if isinstance(v, dict):
#                 safe[k] = {
#                     kk: self._serialize_value(vv)
#                     for kk, vv in v.items()
#                 }
#             else:
#                 safe[k] = self._serialize_value(v)
#         return safe

#     # ==================================================
#     # CORE: ON TICKS
#     # ==================================================
#     def on_ticks(self, ws, ticks):
#         if not ticks:
#             return

#         log.info(f"🔥 LIVE MARKET TICK BATCH | count={len(ticks)}")

#         for raw_tick in ticks:
#             try:
#                 safe_tick = self.serialize_tick(raw_tick)

#                 # ---------------------------------
#                 # 1️⃣ UI → FULL MARKET JSON
#                 # ---------------------------------
#                 asyncio.run_coroutine_threadsafe(
#                     self.broadcaster.broadcast_tick(safe_tick),
#                     self.loop
#                 )

#                 # ---------------------------------
#                 # 2️⃣ CORE FIELDS
#                 # ---------------------------------
#                 exch_ts = safe_tick.get("exchange_timestamp")
#                 token = safe_tick.get("instrument_token")
#                 price = safe_tick.get("last_price")

#                 if not exch_ts or token is None or price is None:
#                     continue

#                 # ---------------------------------
#                 # 3️⃣ SAVE LTP (REDIS)
#                 # ---------------------------------
#                 self.redis.set(
#                     f"ltp:{token}",
#                     price,
#                     ex=5
#                 )

#                 # ---------------------------------
#                 # 4️⃣ REDIS STREAM → CANDLES
#                 # ---------------------------------
#                 epoch_ts = int(
#                     datetime.fromisoformat(exch_ts).timestamp()
#                 )

#                 self.redis.xadd(
#                     f"tick_stream:{token}",
#                     {
#                         "ts": epoch_ts,
#                         "price": price,
#                         "volume": safe_tick.get("volume_traded", 0)
#                     }
#                 )

#                 # ---------------------------------
#                 # 🔥 5️⃣ LIVE PnL PUSH (IMPORTANT)
#                 # ---------------------------------
#                 USER_ID = 1  # ⚠️ for now (later map token → users)
#                 self.pnl_pusher.on_tick(USER_ID)

#             except Exception as e:
#                 log.exception(f"❌ on_ticks processing error: {e}")
