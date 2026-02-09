
#risk_settings_routes.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from pydantic import BaseModel, Field

from app.db import SessionLocal
from app.core.security import get_current_user_row

router = APIRouter(prefix="/api/risk", tags=["Risk Management"])


# =====================================================
# SCHEMA (ABSOLUTE RISK MODEL – PRODUCTION STANDARD)
# =====================================================
class RiskSettingsPayload(BaseModel):
    max_trade_loss: float = Field(gt=0, description="Max loss per trade in ₹")
    max_daily_loss: float = Field(gt=0, description="Max daily loss in ₹")
    max_trades_per_day: int = Field(ge=1, le=50)
    max_open_positions: int = Field(ge=1, le=20)


# =====================================================
# UPSERT RISK SETTINGS
# =====================================================
@router.post("/settings")
def upsert_risk_settings(
    payload: RiskSettingsPayload,
    user=Depends(get_current_user_row)
):
    db = SessionLocal()
    try:
        db.execute(
            text("""
                INSERT INTO risk_settings
                (user_id, max_trade_loss, max_daily_loss,
                 max_trades_per_day, max_open_positions)
                VALUES (:u, :a, :b, :c, :d)
                ON CONFLICT (user_id)
                DO UPDATE SET
                    max_trade_loss = EXCLUDED.max_trade_loss,
                    max_daily_loss = EXCLUDED.max_daily_loss,
                    max_trades_per_day = EXCLUDED.max_trades_per_day,
                    max_open_positions = EXCLUDED.max_open_positions,
                    updated_at = now()
            """),
            {
                "u": user["id"],
                "a": payload.max_trade_loss,
                "b": payload.max_daily_loss,
                "c": payload.max_trades_per_day,
                "d": payload.max_open_positions,
            }
        )
        db.commit()
        return {"ok": True}
    finally:
        db.close()


# =====================================================
# GET CURRENT RISK SETTINGS
# =====================================================
@router.get("/settings")
def get_risk_settings(user=Depends(get_current_user_row)):
    db = SessionLocal()
    try:
        row = db.execute(
            text("""
                SELECT max_trade_loss,
                       max_daily_loss,
                       max_trades_per_day,
                       max_open_positions
                FROM risk_settings
                WHERE user_id=:u
            """),
            {"u": user["id"]}
        ).first()

        if not row:
            return {
                "configured": False
            }

        return {
            "configured": True,
            **dict(row._mapping)
        }
    finally:
        db.close()
