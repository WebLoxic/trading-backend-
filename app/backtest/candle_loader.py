
#candle_loader.py

from sqlalchemy import text
from datetime import timezone
from app.db import SessionLocal


MAX_CANDLES = 50_000


def load_candles(
    instrument_token: int,
    timeframe: str,
    from_date,
    to_date,
):
    """
    Production-safe candle loader
    - NO inference / future data
    - Sorted, deduplicated
    - Candle count protected
    """

    db = SessionLocal()
    try:
        rows = db.execute(
            text("""
                SELECT
                    timestamp,
                    open,
                    high,
                    low,
                    close,
                    volume
                FROM historical_candles
                WHERE token = :token
                  AND timeframe = :tf
                  AND timestamp >= :start
                  AND timestamp <= :end
                ORDER BY timestamp ASC
                LIMIT :limit
            """),
            {
                "token": instrument_token,
                "tf": timeframe,
                "start": from_date,
                "end": to_date,
                "limit": MAX_CANDLES + 1,
            },
        ).fetchall()

        candles = []
        seen_ts = set()

        for r in rows:
            ts = r.timestamp

            # normalize timezone (important)
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)

            if ts in seen_ts:
                continue

            seen_ts.add(ts)

            candles.append(
                {
                    "timestamp": ts,
                    "open": float(r.open),
                    "high": float(r.high),
                    "low": float(r.low),
                    "close": float(r.close),
                    "volume": float(r.volume),
                }
            )

        if len(candles) > MAX_CANDLES:
            raise ValueError(
                f"Too many candles requested "
                f"(max {MAX_CANDLES})"
            )

        if not candles:
            raise ValueError("No historical candles found")

        return candles

    finally:
        db.close()
