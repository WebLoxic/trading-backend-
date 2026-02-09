
# macd.py 

import numpy as np

def macd_series(candles, fast=12, slow=26, signal=9):
    if len(candles) < slow + signal:
        return None

    closes = np.array([c["close"] for c in candles], dtype=float)

    def ema(values, period):
        alpha = 2 / (period + 1)
        ema_vals = [values[0]]
        for price in values[1:]:
            ema_vals.append(alpha * price + (1 - alpha) * ema_vals[-1])
        return np.array(ema_vals)

    ema_fast = ema(closes, fast)
    ema_slow = ema(closes, slow)

    macd_line = ema_fast - ema_slow
    signal_line = ema(macd_line, signal)
    histogram = macd_line - signal_line

    return {
        "macd": round(float(macd_line[-1]), 4),
        "signal": round(float(signal_line[-1]), 4),
        "histogram": round(float(histogram[-1]), 4),
    }
