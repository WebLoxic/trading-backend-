

#pnl_routes.py 


from fastapi import APIRouter, Depends
from sqlalchemy import text
from app.db import SessionLocal
from app.core.security import get_current_user_row

router = APIRouter(prefix="/api/pnl", tags=["PnL"])


@router.get("/summary")
def pnl_summary(user=Depends(get_current_user_row)):
    db = SessionLocal()
    try:
        uid = user["id"]

        daily_pnl = db.execute(
            text("""
                SELECT COALESCE(SUM(pnl),0)
                FROM trade_audit_logs
                WHERE user_id=:u
                AND created_at::date = CURRENT_DATE
            """),
            {"u": uid}
        ).scalar()

        total_pnl = db.execute(
            text("""
                SELECT COALESCE(SUM(pnl),0)
                FROM trade_audit_logs
                WHERE user_id=:u
            """),
            {"u": uid}
        ).scalar()

        open_pnl = db.execute(
            text("""
                SELECT COALESCE(SUM(unrealized_pnl),0)
                FROM positions_live
                WHERE user_id=:u
            """),
            {"u": uid}
        ).scalar()

        trades_today = db.execute(
            text("""
                SELECT COUNT(*)
                FROM trade_audit_logs
                WHERE user_id=:u
                AND created_at::date = CURRENT_DATE
            """),
            {"u": uid}
        ).scalar()

        strategy_pnl = db.execute(
            text("""
                SELECT strategy, COALESCE(SUM(pnl),0) AS pnl
                FROM trade_audit_logs
                WHERE user_id=:u
                GROUP BY strategy
            """),
            {"u": uid}
        ).fetchall()

        return {
            "daily_pnl": float(daily_pnl),
            "open_pnl": float(open_pnl),
            "total_pnl": float(total_pnl),
            "trades_today": trades_today,
            "strategy_pnl": [
                {"strategy": r.strategy, "pnl": float(r.pnl)}
                for r in strategy_pnl
            ]
        }
    finally:
        db.close()
