

# #orders_routes.py

# from fastapi import APIRouter, HTTPException
# from pydantic import BaseModel
# from sqlalchemy import text
# from decimal import Decimal
# import logging
# import os

# from app.db import SessionLocal
# from app.utils.trade_mode import get_trade_mode

# from app.broker.paper_executor import place_order as paper_order
# from app.broker.zerodha_executor import place_order as live_order
# from app.kite_client import kite_client  # ✅ broker price source

# # ---------------- LOG ----------------
# log = logging.getLogger("orders")

# router = APIRouter(prefix="/orders", tags=["Orders"])

# # ---------------- OPTIONAL REDIS ----------------
# REDIS_URL = os.getenv("REDIS_URL")
# r = None
# if REDIS_URL:
#     try:
#         import redis
#         r = redis.Redis.from_url(REDIS_URL, decode_responses=True)
#     except Exception:
#         r = None


# # =================================================
# # REQUEST MODEL
# # =================================================
# class BuySellOrderRequest(BaseModel):
#     user_id: int
#     instrument_token: int
#     symbol: str
#     exchange: str
#     quantity: int


# # =================================================
# # EXECUTOR SELECTOR
# # =================================================
# def get_executor():
#     mode = get_trade_mode()   # PAPER / LIVE
#     log.info("🧠 TRADE MODE = %s", mode)
#     return live_order if mode == "LIVE" else paper_order


# # =================================================
# # 🔥 SAFE LTP FETCH (NO REDIS DEPENDENCY)
# # =================================================
# def get_live_ltp(token: int) -> Decimal:
#     """
#     Priority:
#     1️⃣ Redis cache (if available)
#     2️⃣ Zerodha broker quote (source of truth)
#     """
#     # 1️⃣ Redis cache (optional)
#     if r:
#         try:
#             cached = r.get(f"ltp:{token}")
#             if cached:
#                 return Decimal(cached)
#         except Exception:
#             pass

#     # 2️⃣ Broker fallback (REAL PRICE)
#     try:
#         kite = kite_client.get_user_kite(user_id=1)  # adjust user mapping later
#         quote = kite.quote([token])
#         q = list(quote.values())[0]
#         return Decimal(str(q["last_price"]))
#     except Exception as e:
#         log.error("❌ LTP fetch failed from broker: %s", e)
#         raise HTTPException(400, "Live price not available")


# # =================================================
# # BUY ORDER
# # =================================================
# @router.post("/buy")
# def buy_order(req: BuySellOrderRequest):

#     if req.quantity <= 0:
#         raise HTTPException(400, "Quantity must be greater than 0")

#     price = get_live_ltp(req.instrument_token)
#     executor = get_executor()

#     db = SessionLocal()
#     try:
#         result = executor(
#             user_id=req.user_id,
#             instrument_token=req.instrument_token,
#             symbol=req.symbol,
#             exchange=req.exchange,
#             side="BUY",
#             quantity=req.quantity,
#             price=price,
#         )

#         if result.get("status") == "REJECTED":
#             raise HTTPException(400, result.get("reason", "Order rejected"))

#         db.execute(
#             text("""
#                 INSERT INTO order_executions
#                 (user_id, instrument_token, symbol, exchange,
#                  side, quantity, broker_order_id, average_price, status)
#                 VALUES
#                 (:uid, :token, :symbol, :exchange,
#                  'BUY', :qty, :oid, :price, :status)
#             """),
#             {
#                 "uid": req.user_id,
#                 "token": req.instrument_token,
#                 "symbol": req.symbol,
#                 "exchange": req.exchange,
#                 "qty": req.quantity,
#                 "oid": result.get("order_id"),
#                 "price": result["filled_price"],
#                 "status": result["status"],
#             }
#         )

#         db.commit()

#         return {
#             "status": "BUY_EXECUTED",
#             "order_id": result.get("order_id"),
#             "filled_price": float(result["filled_price"]),
#         }

#     finally:
#         db.close()


# # =================================================
# # SELL ORDER
# # =================================================
# @router.post("/sell")
# def sell_order(req: BuySellOrderRequest):

#     if req.quantity <= 0:
#         raise HTTPException(400, "Quantity must be greater than 0")

#     price = get_live_ltp(req.instrument_token)
#     executor = get_executor()

#     db = SessionLocal()
#     try:
#         result = executor(
#             user_id=req.user_id,
#             instrument_token=req.instrument_token,
#             symbol=req.symbol,
#             exchange=req.exchange,
#             side="SELL",
#             quantity=req.quantity,
#             price=price,
#         )

#         if result.get("status") == "REJECTED":
#             raise HTTPException(400, result.get("reason", "Order rejected"))

#         db.execute(
#             text("""
#                 INSERT INTO order_executions
#                 (user_id, instrument_token, symbol, exchange,
#                  side, quantity, broker_order_id, average_price, status)
#                 VALUES
#                 (:uid, :token, :symbol, :exchange,
#                  'SELL', :qty, :oid, :price, :status)
#             """),
#             {
#                 "uid": req.user_id,
#                 "token": req.instrument_token,
#                 "symbol": req.symbol,
#                 "exchange": req.exchange,
#                 "qty": req.quantity,
#                 "oid": result.get("order_id"),
#                 "price": result["filled_price"],
#                 "status": result["status"],
#             }
#         )

#         db.commit()

#         return {
#             "status": "SELL_EXECUTED",
#             "order_id": result.get("order_id"),
#             "filled_price": float(result["filled_price"]),
#         }

#     finally:
#         db.close()







# orders_routes.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from decimal import Decimal
import logging
import os
from typing import Optional

from app.db import SessionLocal
from app.utils.trade_mode import get_trade_mode

from app.broker.paper_executor import place_order as paper_order
from app.broker.zerodha_executor import place_order as live_order
from app.kite_client import kite_client  # broker price source

# ---------------- LOG ----------------
log = logging.getLogger("orders")

router = APIRouter(prefix="/orders", tags=["Orders"])

# ---------------- OPTIONAL REDIS ----------------
REDIS_URL = os.getenv("REDIS_URL")
r = None
if REDIS_URL:
    try:
        import redis
        r = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    except Exception:
        r = None


# =================================================
# REQUEST MODEL
# =================================================
class BuySellOrderRequest(BaseModel):
    user_id: int
    instrument_token: int
    symbol: str
    exchange: str
    quantity: int

    # OPTIONAL
    stoploss: Optional[float] = None
    target: Optional[float] = None


# =================================================
# EXECUTOR SELECTOR
# =================================================
def get_executor():
    mode = get_trade_mode()   # PAPER / LIVE
    log.info("🧠 TRADE MODE = %s", mode)
    return live_order if mode == "LIVE" else paper_order


# =================================================
# 🔥 SAFE LTP FETCH (REALTIME PRICE)
# =================================================
def get_live_ltp(token: int) -> Decimal:
    """
    Priority:
    1️⃣ Redis cache (if available)
    2️⃣ Zerodha broker quote (source of truth)
    """
    # 1️⃣ Redis
    if r:
        try:
            cached = r.get(f"ltp:{token}")
            if cached:
                return Decimal(cached)
        except Exception:
            pass

    # 2️⃣ Broker
    try:
        kite = kite_client.get_user_kite(user_id=1)  # map user properly later
        quote = kite.quote([token])
        q = list(quote.values())[0]
        return Decimal(str(q["last_price"]))
    except Exception as e:
        log.error("❌ LTP fetch failed: %s", e)
        raise HTTPException(400, "Live price not available")


# =================================================
# 🔐 SL / TP VALIDATION
# =================================================
def validate_sl_tp(side: str, entry_price: Decimal, sl, tp):
    if side == "BUY":
        if sl is not None and Decimal(str(sl)) >= entry_price:
            raise HTTPException(400, "SL must be below entry price for BUY")
        if tp is not None and Decimal(str(tp)) <= entry_price:
            raise HTTPException(400, "Target must be above entry price for BUY")

    if side == "SELL":
        if sl is not None and Decimal(str(sl)) <= entry_price:
            raise HTTPException(400, "SL must be above entry price for SELL")
        if tp is not None and Decimal(str(tp)) >= entry_price:
            raise HTTPException(400, "Target must be below entry price for SELL")


# =================================================
# BUY ORDER
# =================================================
@router.post("/buy")
def buy_order(req: BuySellOrderRequest):

    if req.quantity <= 0:
        raise HTTPException(400, "Quantity must be greater than 0")

    entry_price = get_live_ltp(req.instrument_token)
    validate_sl_tp("BUY", entry_price, req.stoploss, req.target)

    executor = get_executor()
    db = SessionLocal()

    try:
        # 1️⃣ MAIN ENTRY ORDER
        result = executor(
            user_id=req.user_id,
            instrument_token=req.instrument_token,
            symbol=req.symbol,
            exchange=req.exchange,
            side="BUY",
            quantity=req.quantity,
            price=entry_price,
        )

        if result.get("status") == "REJECTED":
            raise HTTPException(400, result.get("reason", "Order rejected"))

        broker_order_id = result.get("order_id")
        filled_price = Decimal(str(result["filled_price"]))

        # 2️⃣ OPTIONAL SL (SELL SL-M)
        if req.stoploss is not None:
            live_order(
                user_id=req.user_id,
                instrument_token=req.instrument_token,
                symbol=req.symbol,
                exchange=req.exchange,
                side="SELL",
                quantity=req.quantity,
                price=req.stoploss,
                order_type="SL-M",
                trigger_price=req.stoploss,
            )

        # 3️⃣ OPTIONAL TARGET (SELL LIMIT)
        if req.target is not None:
            live_order(
                user_id=req.user_id,
                instrument_token=req.instrument_token,
                symbol=req.symbol,
                exchange=req.exchange,
                side="SELL",
                quantity=req.quantity,
                price=req.target,
                order_type="LIMIT",
            )

        # 4️⃣ DB LOG
        db.execute(
            text("""
                INSERT INTO order_executions
                (user_id, instrument_token, symbol, exchange,
                 side, quantity, broker_order_id, average_price, status)
                VALUES
                (:uid, :token, :symbol, :exchange,
                 'BUY', :qty, :oid, :price, :status)
            """),
            {
                "uid": req.user_id,
                "token": req.instrument_token,
                "symbol": req.symbol,
                "exchange": req.exchange,
                "qty": req.quantity,
                "oid": broker_order_id,
                "price": filled_price,
                "status": result["status"],
            }
        )

        db.commit()

        return {
            "status": "BUY_EXECUTED",
            "order_id": broker_order_id,
            "filled_price": float(filled_price),
            "stoploss": req.stoploss,
            "target": req.target,
        }

    finally:
        db.close()


# =================================================
# SELL ORDER
# =================================================
@router.post("/sell")
def sell_order(req: BuySellOrderRequest):

    if req.quantity <= 0:
        raise HTTPException(400, "Quantity must be greater than 0")

    entry_price = get_live_ltp(req.instrument_token)
    validate_sl_tp("SELL", entry_price, req.stoploss, req.target)

    executor = get_executor()
    db = SessionLocal()

    try:
        # 1️⃣ MAIN ENTRY ORDER
        result = executor(
            user_id=req.user_id,
            instrument_token=req.instrument_token,
            symbol=req.symbol,
            exchange=req.exchange,
            side="SELL",
            quantity=req.quantity,
            price=entry_price,
        )

        if result.get("status") == "REJECTED":
            raise HTTPException(400, result.get("reason", "Order rejected"))

        broker_order_id = result.get("order_id")
        filled_price = Decimal(str(result["filled_price"]))

        # 2️⃣ OPTIONAL SL (BUY SL-M)
        if req.stoploss is not None:
            live_order(
                user_id=req.user_id,
                instrument_token=req.instrument_token,
                symbol=req.symbol,
                exchange=req.exchange,
                side="BUY",
                quantity=req.quantity,
                price=req.stoploss,
                order_type="SL-M",
                trigger_price=req.stoploss,
            )

        # 3️⃣ OPTIONAL TARGET (BUY LIMIT)
        if req.target is not None:
            live_order(
                user_id=req.user_id,
                instrument_token=req.instrument_token,
                symbol=req.symbol,
                exchange=req.exchange,
                side="BUY",
                quantity=req.quantity,
                price=req.target,
                order_type="LIMIT",
            )

        # 4️⃣ DB LOG
        db.execute(
            text("""
                INSERT INTO order_executions
                (user_id, instrument_token, symbol, exchange,
                 side, quantity, broker_order_id, average_price, status)
                VALUES
                (:uid, :token, :symbol, :exchange,
                 'SELL', :qty, :oid, :price, :status)
            """),
            {
                "uid": req.user_id,
                "token": req.instrument_token,
                "symbol": req.symbol,
                "exchange": req.exchange,
                "qty": req.quantity,
                "oid": broker_order_id,
                "price": filled_price,
                "status": result["status"],
            }
        )

        db.commit()

        return {
            "status": "SELL_EXECUTED",
            "order_id": broker_order_id,
            "filled_price": float(filled_price),
            "stoploss": req.stoploss,
            "target": req.target,
        }

    finally:
        db.close()
