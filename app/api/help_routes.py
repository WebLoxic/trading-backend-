# app/api/help_routes.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from decimal import Decimal
import uuid

from app.db import get_db
from app.models.wallet_model import WalletBalance, WalletTransaction
from app.deps import get_current_user_row   # ✅ existing auth

router = APIRouter(prefix="/help", tags=["help / admin"])


# -------------------------
# helpers
# -------------------------
def get_or_create_wallet(db: Session, user_id: int) -> WalletBalance:
    wallet = db.query(WalletBalance).filter_by(user_id=user_id).first()
    if not wallet:
        wallet = WalletBalance(user_id=user_id, balance=0)
        db.add(wallet)
        db.flush()
    return wallet


def admin_wallet_adjustment(
    db: Session,
    user_id: int,
    amount: Decimal,
    reason: str,
    note: str,
):
    if amount == 0:
        raise HTTPException(status_code=400, detail="Amount cannot be zero")

    wallet = get_or_create_wallet(db, user_id)

    wallet.balance += amount
    if wallet.balance < 0:
        raise HTTPException(status_code=400, detail="Wallet balance cannot go negative")

    txn = WalletTransaction(
        user_id=user_id,
        amount=amount,
        reason=reason,
        reference_id=str(uuid.uuid4()),
        note=note,
    )

    db.add(txn)
    db.commit()

    return {
        "ok": True,
        "adjusted": float(amount),
        "balance": float(wallet.balance),
        "reason": reason,
    }


# -------------------------
# APIs (ENDPOINTS UNCHANGED)
# -------------------------

@router.post("/goodwill-credit")
def goodwill_credit(
    user_id: int,
    amount: Decimal,
    note: str,
    db: Session = Depends(get_db),
    admin=Depends(get_current_user_row),
):
    # 🔐 admin check (replaces get_current_admin_user)
    if not admin.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")

    return admin_wallet_adjustment(
        db=db,
        user_id=user_id,
        amount=amount,
        reason="help_compensation",
        note=note,
    )


@router.post("/admin-adjustment")
def admin_adjustment(
    user_id: int,
    amount: Decimal,
    note: str,
    db: Session = Depends(get_db),
    admin=Depends(get_current_user_row),
):
    if not admin.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")

    return admin_wallet_adjustment(
        db=db,
        user_id=user_id,
        amount=amount,
        reason="admin_adjustment",
        note=note,
    )


@router.post("/penalty-reversal")
def penalty_reversal(
    user_id: int,
    amount: Decimal,
    note: str,
    db: Session = Depends(get_db),
    admin=Depends(get_current_user_row),
):
    if not admin.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")

    return admin_wallet_adjustment(
        db=db,
        user_id=user_id,
        amount=amount,
        reason="penalty_reversal",
        note=note,
    )
