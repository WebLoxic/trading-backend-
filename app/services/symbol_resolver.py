
#symbol_resolver.py 

import logging
from sqlalchemy import text
from app.db import SessionLocal

log = logging.getLogger("symbol_resolver")

def get_symbol_by_token(token: int | str) -> str | None:
    """
    Zerodha instrument_token (int/text) → tradingsymbol
    SAFE: handles TEXT column properly
    """

    db = SessionLocal()
    try:
        result = db.execute(
            text("""
                SELECT tradingsymbol
                FROM instruments
                WHERE instrument_token = :token
                LIMIT 1
            """),
            {"token": str(token)}   # 🔥 CRITICAL FIX
        ).fetchone()

        if not result:
            log.warning("⚠️ No symbol found for token=%s", token)
            return None

        return result.tradingsymbol

    except Exception:
        log.exception("🔥 Symbol resolver error")
        return None

    finally:
        db.close()
