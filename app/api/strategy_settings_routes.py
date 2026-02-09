# app/api/strategy_settings_routes.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from pydantic import BaseModel

from app.db import SessionLocal
from app.core.security import get_current_user_row
from app.strategy.strategy_registry import STRATEGY_REGISTRY

router = APIRouter(
    prefix="/api/strategy",
    tags=["Strategy Settings"]
)


class StrategyToggle(BaseModel):
    strategy_key: str
    auto_trade: bool


@router.post("/auto-trade")
def toggle_strategy_auto_trade(
    payload: StrategyToggle,
    user=Depends(get_current_user_row)
):
    """
    Enable / disable auto-trade for a given strategy.
    """

    if payload.strategy_key not in STRATEGY_REGISTRY:
        raise HTTPException(
            status_code=400,
            detail="INVALID_STRATEGY_KEY"
        )

    db = SessionLocal()
    try:
        db.execute(
            text("""
                INSERT INTO strategy_settings (
                    user_id,
                    strategy_key,
                    auto_trade,
                    updated_at
                )
                VALUES (
                    :uid,
                    :key,
                    :auto,
                    NOW()
                )
                ON CONFLICT (user_id, strategy_key)
                DO UPDATE SET
                    auto_trade = EXCLUDED.auto_trade,
                    updated_at = NOW()
            """),
            {
                "uid": user["id"],
                "key": payload.strategy_key,
                "auto": payload.auto_trade,
            }
        )

        db.commit()

        return {
            "ok": True,
            "strategy_key": payload.strategy_key,
            "auto_trade": payload.auto_trade,
        }

    finally:
        db.close()
