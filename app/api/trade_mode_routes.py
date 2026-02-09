

#trade_mode_routes.py

from fastapi import APIRouter
from sqlalchemy import text
from app.db import SessionLocal

router = APIRouter(prefix="/trade", tags=["Trade Mode"])

@router.get("/mode")
def get_mode():
    db = SessionLocal()
    try:
        mode = db.execute(
            text("SELECT mode FROM trade_settings ORDER BY id DESC LIMIT 1")
        ).scalar()
        return {"mode": mode}
    finally:
        db.close()


@router.post("/mode/{mode}")
def set_mode(mode: str):
    mode = mode.upper()
    if mode not in ("PAPER", "LIVE"):
        return {"error": "Invalid mode"}

    db = SessionLocal()
    try:
        db.execute(
            text("INSERT INTO trade_settings (mode) VALUES (:mode)"),
            {"mode": mode}
        )
        db.commit()
        return {"status": "OK", "mode": mode}
    finally:
        db.close()
