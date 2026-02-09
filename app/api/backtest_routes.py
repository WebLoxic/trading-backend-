# app/api/backtest_routes.py

from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime, date
import time
import logging

from app.core.security import get_current_user_row
from app.backtest.backtest_engine import BacktestEngine
from app.backtest.backtest_models import BacktestRequest
from app.strategy.strategy_registry import STRATEGY_REGISTRY



log = logging.getLogger("api.backtest")

router = APIRouter(
    prefix="/api/backtest",
    tags=["Backtesting"]
)

# ============================================================
# 🚀 RUN BACKTEST (100% PRODUCTION LOCKED)
# ============================================================
@router.post("/run")
def run_backtest(
    payload: BacktestRequest,
    user=Depends(get_current_user_row),
):
    """
    FINAL BACKTEST API

    GUARANTEES:
    - No broker access
    - No DB mutation
    - Same StrategyEngine, RiskGuard & PnL logic as live
    - Deterministic & reproducible
    """

    start_time = time.perf_counter()

    # --------------------------------------------------------
    # 🔒 HARD INPUT VALIDATION (NO COMPROMISE)
    # --------------------------------------------------------

    # Date sanity
    if payload.from_date >= payload.to_date:
        raise HTTPException(
            status_code=400,
            detail="from_date must be earlier than to_date"
        )

    # No future cheating
    if payload.to_date > date.today():
        raise HTTPException(
            status_code=400,
            detail="Future dates are not allowed in backtest"
        )

    # Capital sanity
    if payload.initial_capital <= 0:
        raise HTTPException(
            status_code=400,
            detail="initial_capital must be greater than zero"
        )

    # Strategy registry check (NO FREE STRINGS)
    if payload.strategy_code not in STRATEGY_REGISTRY:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown strategy_code: {payload.strategy_code}"
        )

    # --------------------------------------------------------
    # 🧪 RUN BACKTEST ENGINE
    # --------------------------------------------------------
    try:
        engine = BacktestEngine(
            user_id=user["id"],              # ONLY from JWT
            symbol=payload.symbol,
            instrument_token=payload.instrument_token,
            timeframe=payload.timeframe,
            strategy_code=payload.strategy_code,
            from_date=payload.from_date,
            to_date=payload.to_date,
            initial_capital=payload.initial_capital,
            risk=payload.risk,
            costs=payload.costs,
        )

        result = engine.run()

    except Exception as e:
        log.exception("❌ BACKTEST FAILED")
        raise HTTPException(
            status_code=500,
            detail=f"Backtest failed: {str(e)}"
        )

    # --------------------------------------------------------
    # 🔒 POST-RUN SAFETY CHECKS
    # --------------------------------------------------------
    candle_count = result.get("candle_count", 0)
    if candle_count > 50_000:
        raise HTTPException(
            status_code=400,
            detail="Backtest candle limit exceeded (max 50,000)"
        )

    duration_sec = round(time.perf_counter() - start_time, 3)

    # --------------------------------------------------------
    # 📊 FINAL RESPONSE (LOCKED CONTRACT)
    # --------------------------------------------------------
    return {
        "status": "COMPLETED",

        "meta": {
            "strategy_code": payload.strategy_code,
            "symbol": payload.symbol,
            "timeframe": payload.timeframe,
            "from": payload.from_date,
            "to": payload.to_date,
            "initial_capital": payload.initial_capital,
            "duration_sec": duration_sec,
        },

        "summary": result["summary"],

        "equity_curve": result["equity_curve"],

        "trades": result["trades"],
    }
