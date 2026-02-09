"""
context.py
----------
Market context passed into StrategyEngine.

Same structure used for:
- Live trading
- Backtesting
"""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass(frozen=True)
class MarketContext:
    token: int
    timeframe: str
    ltp: float
    user_id: int

    # Candle / tick timestamp (important for backtest parity)
    timestamp: Optional[datetime] = None
