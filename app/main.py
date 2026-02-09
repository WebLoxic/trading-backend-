import warnings

warnings.filterwarnings(
    "ignore",
    message="Valid config keys have changed in V2*"
)





# =====================================================
# app/main.py
# =====================================================

import os
import sys
import time
import asyncio
import logging
import threading
import subprocess
from datetime import datetime, timedelta
from typing import Optional

from dotenv import load_dotenv
from app.db.redis_client import redis_client
import uvicorn

# =====================================================
# ENV + LOGGING
# =====================================================
load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("app.main")

# =====================================================
# FASTAPI CORE
# =====================================================
from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from starlette.middleware.sessions import SessionMiddleware

from jose import jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy import text

from app.db import SessionLocal, init_db

# =====================================================
# INDICATOR RUNNER (THREAD)
# =====================================================
from app.services.indicator_runner import run_indicator_engine

# =====================================================
# MARKET / ZERODHA
# =====================================================
from app.market_ws import MarketWebSocket
from app.subscription_manager import SubscriptionManager
from app.market_broadcaster import MarketBroadcaster
from app.kite_client import kite_client

# =====================================================
# ACCOUNT SYNC
# =====================================================
from app.services.orders_sync import OrdersSyncService
from app.services.positions_sync import PositionsSyncService
from app.services.funds_sync import FundsSyncService

# =====================================================
# WS BROADCASTERS
# =====================================================
from app.api.orders_ws_routes import order_broadcaster
from app.api.positions_ws_routes import position_broadcaster
from app.api.funds_ws_routes import funds_broadcaster

# =====================================================
# STRATEGY / CACHE / GUARDS
# =====================================================
from app.strategy.engine import StrategyEngine
from app.services.market_cache import market_cache
from app.guards.kill_switch import kill_switch

# =====================================================
# CREATE APP
# =====================================================
app = FastAPI(
    title="QuantX Algo Trading Backend",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

strategy_engine = StrategyEngine(version="v1.0")

# =====================================================
# MIDDLEWARE
# =====================================================
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET", "change_this"),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =====================================================
# AUTH
# =====================================================
SECRET_KEY = os.getenv("JWT_SECRET", "super_secret_key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def create_access_token(user_id: int, email: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": email, "uid": user_id, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


@app.post("/token", response_model=Token)
def token_login(form: OAuth2PasswordRequestForm = Depends()):
    db = SessionLocal()
    try:
        row = db.execute(
            text("SELECT id,email,hashed_password FROM users WHERE email=:e"),
            {"e": form.username},
        ).first()

        if not row or not verify_password(form.password, row.hashed_password):
            raise HTTPException(401, "Invalid credentials")

        token = create_access_token(row.id, row.email)
        return {"access_token": token, "token_type": "bearer"}
    finally:
        db.close()

# =====================================================
# API ROUTES
# =====================================================
from app.api import router as api_router
app.include_router(api_router, prefix="/api")

from app.api.live_candle_ws_routes import router as live_candle_ws_router
app.include_router(live_candle_ws_router)



# =====================================================
# GLOBAL MARKET OBJECTS
# =====================================================
market_ws: Optional[MarketWebSocket] = None
subscription_manager: Optional[SubscriptionManager] = None
market_broadcaster = MarketBroadcaster()

# =====================================================
# HEALTH
# =====================================================
@app.get("/health")
def health():
    return {
        "status": "OK",
        "market_ws": market_ws is not None,
        "strategy_engine": "READY",
        "kill_switch": kill_switch.is_active(),
        "time": int(time.time()),
    }

# =====================================================
# MARKET WEBSOCKET
# =====================================================
@app.websocket("/ws/market/{instrument_token}")
async def ws_market(ws: WebSocket, instrument_token: int):
    await ws.accept()
    log.info(f"🟢 Market WS connected | token={instrument_token}")

    await market_broadcaster.connect(instrument_token, ws)
    market_ws.subscribe(instrument_token)

    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await market_broadcaster.disconnect(instrument_token, ws)
        market_ws.unsubscribe(instrument_token)
        log.info(f"🔴 Market WS disconnected | token={instrument_token}")

# =====================================================
# 🔥 SUBPROCESS HELPERS
# =====================================================
def safe_subprocess(module: str, label: str):
    if os.getenv("RUN_MAIN") != "true" and os.getenv("UVICORN_RELOAD") == "true":
        log.info(f"⏭️ Skipping {label} (reload child)")
        return

    log.info(f"🚀 Starting {label}")
    subprocess.Popen(
        [sys.executable, "-m", module],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
    )

# =====================================================
# STARTUP
# =====================================================
@app.on_event("startup")
async def startup_core():
    global market_ws, subscription_manager

    log.info("🚀 Backend startup initiated")

    init_db()
    log.info("✅ Database initialized")

    if os.environ.get("RUN_MAIN") == "true" or not os.getenv("UVICORN_RELOAD"):

        # 🕯️ Candle Builder
        safe_subprocess("app.candle_builder", "Candle Builder")

        # 🧠 Indicator Runner (THREAD)
        threading.Thread(
            target=run_indicator_engine,
            daemon=True
        ).start()
        log.info("🧠 Indicator Runner Auto-Started")

        # 🧠 MTF Runner
        safe_subprocess("app.mtf_runner", "MTF Runner")

        # 🤖 AI MODEL
        safe_subprocess("app.services.ai_model_runner", "AI Model Runner")

        # 🔗 ML INDICATOR BRIDGE
        safe_subprocess("app.services.ml_indicator_bridge", "ML Indicator Bridge")

        # 📰 SENTIMENT (🔥 ISOLATED)
        safe_subprocess("app.services.sentiment_runner", "Sentiment Runner")

    # -------------------------
    # Market WS
    # -------------------------
    loop = asyncio.get_running_loop()
    kite = kite_client.get_user_kite(user_id=1)

    market_ws = MarketWebSocket(
        api_key=kite.api_key,
        access_token=kite.access_token,
        broadcaster=market_broadcaster,
        redis_client=redis_client,
        loop=loop,
    )
    market_ws.start()
    log.info("📡 Zerodha Market WS started")

    subscription_manager = SubscriptionManager(market_ws)

    # -------------------------
    # REST Sync
    # -------------------------
    await asyncio.sleep(15)

    asyncio.create_task(
        OrdersSyncService(kite, order_broadcaster).poll_orders(user_id=1)
    )
    asyncio.create_task(
        PositionsSyncService(kite, position_broadcaster).poll_positions(user_id=1)
    )
    asyncio.create_task(
        FundsSyncService(kite, funds_broadcaster).poll_funds(user_id=1)
    )

    log.info("🟢 QuantX Backend READY")
    log.info("🧠 Strategy Engine READY (Idle)")
    log.info("📊 Market Cache READY")
    log.info("📡 Waiting for strategy signal subscriptions")

# =====================================================
# SHUTDOWN
# =====================================================
@app.on_event("shutdown")
async def shutdown():
    log.info("🛑 QuantX Backend Stopped")

# =====================================================
# ENTRYPOINT
# =====================================================
if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000)),
        reload=True,
    )
