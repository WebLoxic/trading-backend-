

#trade_mode_guard.py


from sqlalchemy import text
from app.db import SessionLocal

def is_auto_mode(user_id: int) -> bool:
    db = SessionLocal()
    try:
        row = db.execute(
            text("SELECT trade_mode FROM user_settings WHERE user_id=:u"),
            {"u": user_id}
        ).first()
        return row and row.trade_mode == "AUTO"
    finally:
        db.close()
