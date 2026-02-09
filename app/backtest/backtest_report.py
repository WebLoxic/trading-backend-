import pandas as pd
import numpy as np

# app/backtest/backtest_report.py

class BacktestReport:
    """
    Production-level backtest report generator.
    Uses absolute PnL (₹), same as live trading & PnL engine.
    """

    def __init__(self, initial_capital: float = 100000):
        self.initial_capital = initial_capital
        self.capital = initial_capital
        self.trades = []  # list of realized PnL per trade

    # --------------------------------------------------
    # RECORD TRADE
    # --------------------------------------------------
    def record_trade(self, pnl: float):
        self.trades.append(pnl)
        self.capital += pnl

    # --------------------------------------------------
    # GENERATE FINAL REPORT
    # --------------------------------------------------
    def generate(self) -> dict:
        if not self.trades:
            return {
                "initial_capital": self.initial_capital,
                "final_capital": self.capital,
                "net_pnl": 0.0,
                "total_trades": 0,
                "win_rate": 0.0,
                "avg_win": 0.0,
                "avg_loss": 0.0,
                "max_drawdown": 0.0,
            }

        wins = [p for p in self.trades if p > 0]
        losses = [p for p in self.trades if p < 0]

        # -------- Drawdown (ABSOLUTE ₹) --------
        running = self.initial_capital
        peak = running
        max_drawdown = 0.0

        for pnl in self.trades:
            running += pnl
            peak = max(peak, running)
            max_drawdown = min(max_drawdown, running - peak)

        return {
            "initial_capital": round(self.initial_capital, 2),
            "final_capital": round(self.capital, 2),
            "net_pnl": round(self.capital - self.initial_capital, 2),
            "total_trades": len(self.trades),
            "win_rate": round(len(wins) / len(self.trades) * 100, 2),
            "avg_win": round(sum(wins) / len(wins), 2) if wins else 0.0,
            "avg_loss": round(sum(losses) / len(losses), 2) if losses else 0.0,
            "max_drawdown": round(max_drawdown, 2),
        }
