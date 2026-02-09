# app/api/strategy_routes.py

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from app.db import SessionLocal
from app.core.auth import get_current_user

router = APIRouter(
    prefix="/api/strategy",
    tags=["Strategy"]
)


@router.get("/signals")
def get_strategy_signals(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user=Depends(get_current_user),
):
    """
    Returns recent strategy signals for logged-in user.
    Used by UI for signal history / analytics.
    """

    db = SessionLocal()
    try:
        rows = db.execute(
            text("""
                SELECT
                    id,
                    strategy_key,
                    token,
                    timeframe,
                    signal,
                    strength,
                    reason,
                    created_at
                FROM strategy_signals
                WHERE user_id = :uid
                ORDER BY created_at DESC
                LIMIT :limit OFFSET :offset
            """),
            {
                "uid": user["id"],
                "limit": limit,
                "offset": offset,
            }
        ).fetchall()

        return {
            "items": [dict(r._mapping) for r in rows],
            "limit": limit,
            "offset": offset,
        }

    finally:
        db.close()
