

#user_settings_routes.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from pydantic import BaseModel

from app.db import SessionLocal
from app.core.security import get_current_user_row

router = APIRouter(prefix="/api/user", tags=["User Settings"])


class TradeModePayload(BaseModel):
    mode: str


@router.post("/trade-mode")
def update_trade_mode(
    payload: TradeModePayload,
    user=Depends(get_current_user_row)
):
    mode = payload.mode.upper()

    if mode not in ("AUTO", "MANUAL"):
        raise HTTPException(400, "Invalid trade mode")

    db = SessionLocal()
    try:
        db.execute(
            text("""
                INSERT INTO user_settings (user_id, trade_mode)
                VALUES (:uid, :mode)
                ON CONFLICT (user_id)
                DO UPDATE SET trade_mode = EXCLUDED.trade_mode,
                              updated_at = now()
            """),
            {"uid": user["id"], "mode": mode}
        )
        db.commit()
        return {"ok": True, "trade_mode": mode}
    finally:
        db.close()
