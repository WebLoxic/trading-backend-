
#backtest_models.py

from pydantic import BaseModel, Field, validator
from datetime import date
from typing import Optional


class RiskConfig(BaseModel):
    max_risk_per_trade_pct: float = Field(..., gt=0, le=100)
    max_daily_loss_pct: float = Field(..., gt=0, le=100)
    max_open_trades: int = Field(..., gt=0)


class CostConfig(BaseModel):
    slippage_pct: float = Field(0.0, ge=0)
    brokerage_pct: float = Field(0.0, ge=0)


class BacktestRequest(BaseModel):
    # 🔒 Instrument identity
    symbol: str
    instrument_token: int

    # 🔒 Strategy identity
    strategy_code: str

    # 🔒 Market scope
    timeframe: str
    from_date: date
    to_date: date

    # 🔒 Capital
    initial_capital: float = Field(..., gt=0)

    # 🔒 Risk & cost assumptions
    risk: RiskConfig
    costs: CostConfig

    # ---------------- VALIDATIONS ----------------

    @validator("to_date")
    def validate_dates(cls, v, values):
        from_date = values.get("from_date")
        if from_date and v <= from_date:
            raise ValueError("to_date must be greater than from_date")
        return v

    @validator("timeframe")
    def validate_timeframe(cls, v):
        allowed = {"1m", "3m", "5m", "15m", "30m", "1h", "1d"}
        if v not in allowed:
            raise ValueError(f"Invalid timeframe: {v}")
        return v

    @validator("strategy_code")
    def validate_strategy_code(cls, v):
        if not v.isupper():
            raise ValueError("strategy_code must be uppercase")
        return v
