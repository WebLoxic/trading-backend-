# app/api/rewards_routes.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from decimal import Decimal
import uuid

from app.db import get_db
from app.models.wallet_model import WalletBalance, WalletTransaction
from app.deps import get_current_user_row   # ✅ correct auth

router = APIRouter(prefix="/rewards", tags=["rewards"])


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


def credit_wallet(
    db: Session,
    user_id: int,
    amount: Decimal,
    reason: str,
    note: str = None,
    meta: dict | None = None,
    reference_id: str | None = None,
):
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")

    wallet = get_or_create_wallet(db, user_id)

    wallet.balance += amount

    txn = WalletTransaction(
        user_id=user_id,
        amount=amount,
        reason=reason,
        reference_id=reference_id or str(uuid.uuid4()),
        note=note,
        meta=meta or {},
    )

    db.add(txn)
    db.commit()

    return {
        "ok": True,
        "credited": float(amount),
        "balance": float(wallet.balance),
        "reason": reason,
    }


# -------------------------
# APIs (ENDPOINTS UNCHANGED)
# -------------------------

@router.post("/referral-credit")
def referral_reward(
    amount: Decimal,
    db: Session = Depends(get_db),
    user=Depends(get_current_user_row),
):
    return credit_wallet(
        db=db,
        user_id=user["id"],
        amount=amount,
        reason="referral_reward",
        note="Referral reward credit",
    )


@router.post("/promo-credit")
def promo_credit(
    amount: Decimal,
    campaign: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user_row),
):
    return credit_wallet(
        db=db,
        user_id=user["id"],
        amount=amount,
        reason="promo_credit",
        note=f"Promo credit: {campaign}",
        meta={"campaign": campaign},
    )


@router.post("/refund-credit")
def refund_credit(
    amount: Decimal,
    source: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user_row),
):
    return credit_wallet(
        db=db,
        user_id=user["id"],
        amount=amount,
        reason="refund_credit",
        note=f"Refund from {source}",
        meta={"source": source},
    )


@router.get("/balance")
def my_wallet_balance(
    db: Session = Depends(get_db),
    user=Depends(get_current_user_row),
):
    wallet = get_or_create_wallet(db, user["id"])
    return {
        "ok": True,
        "balance": float(wallet.balance),
        "currency": wallet.currency,
    }


@router.get("/transactions")
def my_wallet_transactions(
    db: Session = Depends(get_db),
    user=Depends(get_current_user_row),
    limit: int = 50,
):
    txns = (
        db.query(WalletTransaction)
        .filter_by(user_id=user["id"])
        .order_by(WalletTransaction.created_at.desc())
        .limit(limit)
        .all()
    )

    return {
        "ok": True,
        "transactions": [
            {
                "id": t.id,
                "amount": float(t.amount),
                "reason": t.reason,
                "note": t.note,
                "created_at": t.created_at,
            }
            for t in txns
        ],
    }
