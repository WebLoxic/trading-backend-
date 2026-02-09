

#fetch_zerodha_data.py

import pandas as pd
from datetime import datetime, timedelta

MAX_DAYS = 2000   # Zerodha hard limit

def fetch_zerodha_daily(kite, symbol, from_date, to_date):
    """
    Zerodha-safe DAILY historical fetch with date chunking
    """

    # ------------------------------
    # DATE SAFETY
    # ------------------------------
    if isinstance(from_date, datetime):
        from_date = from_date.date()

    if isinstance(to_date, datetime):
        to_date = to_date.date()

    # ------------------------------
    # SYMBOL → INSTRUMENT TOKEN
    # ------------------------------
    instruments = kite.instruments("NSE")
    token_map = {
        inst["tradingsymbol"]: inst["instrument_token"]
        for inst in instruments
    }

    if symbol not in token_map:
        raise RuntimeError(f"Instrument token not found for {symbol}")

    instrument_token = token_map[symbol]

    # ------------------------------
    # FETCH IN CHUNKS
    # ------------------------------
    all_frames = []
    cur_from = from_date

    while cur_from < to_date:
        cur_to = min(cur_from + timedelta(days=MAX_DAYS), to_date)

        candles = kite.historical_data(
            instrument_token=instrument_token,
            from_date=cur_from.strftime("%Y-%m-%d"),
            to_date=cur_to.strftime("%Y-%m-%d"),
            interval="day"
        )

        if candles:
            df = pd.DataFrame(candles)
            df["date"] = pd.to_datetime(df["date"])
            df.set_index("date", inplace=True)

            df.rename(
                columns={
                    "open": "Open",
                    "high": "High",
                    "low": "Low",
                    "close": "Close",
                    "volume": "Volume",
                },
                inplace=True
            )

            all_frames.append(df)

        # next chunk (avoid overlap)
        cur_from = cur_to + timedelta(days=1)

    if not all_frames:
        return pd.DataFrame()

    return pd.concat(all_frames).sort_index()
