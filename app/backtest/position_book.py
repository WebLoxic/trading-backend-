
#position_book.py


from typing import Dict, List, Optional
from datetime import datetime


class PositionBook:
    """
    Production-grade position book
    - FIFO accounting
    - Safe partial exits
    - Structured trade records
    """

    def __init__(self):
        self._position: Optional[Dict] = None
        self._closed_trades: List[Dict] = []

    # --------------------------------------------------
    # POSITION STATE
    # --------------------------------------------------
    def has_open_position(self) -> bool:
        return self._position is not None

    def open(self, price: float, qty: int, time: datetime):
        if self._position is not None:
            raise RuntimeError("Position already open")

        if qty <= 0:
            raise ValueError("Quantity must be > 0")

        self._position = {
            "entry_price": price,
            "qty": qty,
            "entry_time": time,
        }

    # --------------------------------------------------
    # CLOSE / PARTIAL CLOSE
    # --------------------------------------------------
    def close(
        self,
        price: float,
        time: datetime,
        qty: Optional[int] = None,
        reason: str = "EXIT",
    ) -> Dict:
        if self._position is None:
            raise RuntimeError("No open position to close")

        open_qty = self._position["qty"]

        close_qty = qty if qty is not None else open_qty

        if close_qty <= 0:
            raise ValueError("Close quantity must be > 0")

        if close_qty > open_qty:
            raise RuntimeError(
                f"Attempting to close {close_qty}, "
                f"but only {open_qty} available"
            )

        entry_price = self._position["entry_price"]

        pnl = (price - entry_price) * close_qty

        trade = {
            "entry_time": self._position["entry_time"],
            "exit_time": time,
            "side": "BUY",
            "qty": close_qty,
            "entry_price": entry_price,
            "exit_price": price,
            "pnl": round(pnl, 2),
            "pnl_pct": round(
                ((price - entry_price) / entry_price) * 100, 2
            ),
            "exit_reason": reason,
        }

        # update remaining position
        remaining_qty = open_qty - close_qty

        if remaining_qty == 0:
            self._position = None
        else:
            self._position["qty"] = remaining_qty

        self._closed_trades.append(trade)
        return trade

    # --------------------------------------------------
    # PnL
    # --------------------------------------------------
    def unrealized_pnl(self, current_price: float) -> float:
        if self._position is None:
            return 0.0

        return (
            current_price - self._position["entry_price"]
        ) * self._position["qty"]

    def realized_trades(self) -> List[Dict]:
        return list(self._closed_trades)

    # --------------------------------------------------
    # SAFETY / DEBUG
    # --------------------------------------------------
    def current_position(self) -> Optional[Dict]:
        if self._position is None:
            return None

        return {
            "qty": self._position["qty"],
            "entry_price": self._position["entry_price"],
            "entry_time": self._position["entry_time"],
        }
