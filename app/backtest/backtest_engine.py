

#backtest_engine.py

from datetime import datetime
from typing import Dict, List

from app.strategy.engine import StrategyEngine
from app.strategy.context import MarketContext
from app.backtest.candle_loader import load_candles
from app.backtest.position_book import PositionBook


class BacktestEngine:
    """
    Production-grade backtest engine
    - No broker dependency
    - No DB writes
    - No look-ahead bias
    - Same strategy logic as live
    """

    def __init__(self, user_id: int, config):
        self.user_id = user_id
        self.config = config

        self.strategy = StrategyEngine(version="v1.0")
        self.book = PositionBook()

        self.initial_capital = config.initial_capital
        self.cash = config.initial_capital

        self.trades: List[Dict] = []
        self.equity_curve: List[Dict] = []

        self.peak_equity = self.initial_capital
        self.max_drawdown = 0.0

    # --------------------------------------------------
    # MAIN RUN
    # --------------------------------------------------
    def run(self) -> Dict:
        candles = load_candles(
            instrument_token=self.config.instrument_token,
            timeframe=self.config.timeframe,
            from_date=self.config.from_date,
            to_date=self.config.to_date,
        )

        for candle in candles:
            self._on_candle(candle)

        # force exit at last candle
        self._close_open_position_at_end(candles[-1])

        return self._build_result()

    # --------------------------------------------------
    # PER CANDLE LOGIC
    # --------------------------------------------------
    def _on_candle(self, candle: Dict):
        ltp = candle["close"]
        timestamp = candle["timestamp"]

        # build SAME context as live
        context = MarketContext(
            instrument_token=self.config.instrument_token,
            timeframe=self.config.timeframe,
            ltp=ltp,
            timestamp=timestamp,
            user_id=self.user_id,
        )

        # strategy decides signal ONLY
        decision = self.strategy.on_candle(context)

        # update equity curve
        equity = self.cash + self.book.unrealized_pnl(ltp)
        self._update_equity(equity, timestamp)

        if not decision:
            return

        signal = decision.signal
        stoploss = decision.stoploss

        # position sizing (risk based)
        qty = self._calculate_qty(ltp, stoploss)
        if qty <= 0:
            return

        # ENTRY
        if signal == "BUY" and not self.book.has_open_position():
            self.book.open(
                price=ltp,
                qty=qty,
                time=timestamp,
            )

        # EXIT (strategy exit OR SL hit handled by PositionBook)
        elif signal == "SELL" and self.book.has_open_position():
            trade = self.book.close(
                price=ltp,
                time=timestamp,
                reason="SIGNAL_EXIT",
            )
            self._record_trade(trade)

    # --------------------------------------------------
    # POSITION SIZING (SAFE)
    # --------------------------------------------------
    def _calculate_qty(self, price: float, stoploss: float) -> int:
        risk_pct = self.config.risk.max_risk_per_trade_pct / 100
        max_loss = self.cash * risk_pct

        risk_per_unit = abs(price - stoploss)
        if risk_per_unit <= 0:
            return 0

        qty = int(max_loss / risk_per_unit)
        return max(qty, 0)

    # --------------------------------------------------
    # END CLEANUP
    # --------------------------------------------------
    def _close_open_position_at_end(self, candle: Dict):
        if not self.book.has_open_position():
            return

        trade = self.book.close(
            price=candle["close"],
            time=candle["timestamp"],
            reason="EOD_EXIT",
        )
        self._record_trade(trade)

    # --------------------------------------------------
    # RECORD KEEPING
    # --------------------------------------------------
    def _record_trade(self, trade: Dict):
        self.cash += trade["pnl"]
        self.trades.append(trade)

    def _update_equity(self, equity: float, timestamp):
        self.peak_equity = max(self.peak_equity, equity)
        drawdown = equity - self.peak_equity
        self.max_drawdown = min(self.max_drawdown, drawdown)

        self.equity_curve.append(
            {"timestamp": timestamp, "equity": round(equity, 2)}
        )

    # --------------------------------------------------
    # FINAL RESULT
    # --------------------------------------------------
    def _build_result(self) -> Dict:
        total_trades = len(self.trades)
        wins = [t for t in self.trades if t["pnl"] > 0]
        losses = [t for t in self.trades if t["pnl"] <= 0]

        net_pnl = self.cash - self.initial_capital
        win_rate = (len(wins) / total_trades * 100) if total_trades else 0

        return {
            "status": "COMPLETED",
            "meta": {
                "strategy_code": self.config.strategy_code,
                "symbol": self.config.symbol,
                "timeframe": self.config.timeframe,
                "from": self.config.from_date,
                "to": self.config.to_date,
                "initial_capital": self.initial_capital,
            },
            "summary": {
                "total_trades": total_trades,
                "winning_trades": len(wins),
                "losing_trades": len(losses),
                "win_rate_pct": round(win_rate, 2),
                "net_pnl": round(net_pnl, 2),
                "net_pnl_pct": round(
                    (net_pnl / self.initial_capital) * 100, 2
                ),
                "max_drawdown": round(self.max_drawdown, 2),
            },
            "equity_curve": self.equity_curve,
            "trades": self.trades,
        }
