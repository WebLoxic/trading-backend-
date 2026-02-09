from app.config.trading_mode import TRADING_MODE, TradingMode
from app.execution.paper_broker import place_order as paper_place

# Zerodha live import later
# from app.execution.zerodha_broker import place_order as live_place

def place_order(symbol, side, qty, price):
    if TRADING_MODE == TradingMode.PAPER:
        return paper_place(symbol, side, qty, price)

    elif TRADING_MODE == TradingMode.LIVE:
        return live_place(symbol, side, qty, price)

    else:
        raise RuntimeError("Backtest uses separate engine")
