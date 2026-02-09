
# app/services/wallet_service.py

from sqlalchemy.orm import Session
from decimal import Decimal
from app.models.wallet_model import WalletBalance, WalletTransaction


def credit_wallet(
    db: Session,
    user_email: str,
    amount: Decimal,
    reason: str,
    reference_id: str | None,
    note: str | None = None,
):
    wallet = (
        db.query(WalletBalance)
        .filter(WalletBalance.user_email == user_email)
        .first()
    )

    if not wallet:
        wallet = WalletBalance(user_email=user_email, balance=0)
        db.add(wallet)
        db.flush()

    wallet.balance += float(amount)

    txn = WalletTransaction(
        user_email=user_email,
        amount=float(amount),
        reason=reason,
        reference_id=reference_id,
        note=note,
    )

    db.add(txn)
    db.commit()
