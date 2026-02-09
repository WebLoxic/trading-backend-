
#trade_mode.py

from sqlalchemy import text
from app.db import SessionLocal

def get_trade_mode() -> str:
    db = SessionLocal()
    try:
        mode = db.execute(
            text("SELECT mode FROM trade_settings ORDER BY id DESC LIMIT 1")
        ).scalar()
        return mode or "PAPER"
    finally:
        db.close()
