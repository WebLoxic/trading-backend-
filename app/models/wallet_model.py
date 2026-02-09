# app/models/wallet_model.py

from sqlalchemy import (
    Column,
    Integer,
    Float,
    DateTime,
    Text,
    String,
    JSON,
    UniqueConstraint,
)
from sqlalchemy.sql import func
from app.db import Base


# =====================================================
# WALLET BALANCE (PLATFORM CREDITS ONLY)
# =====================================================

class WalletBalance(Base):
    """
    Platform credit wallet.
    NOT real money.
    NOT withdrawable.

    Used ONLY for:
    - referral rewards
    - promo / bonus credits
    - refunds (as credits)
    - help / support / admin adjustments
    """
    __tablename__ = "wallet_balances"

    id = Column(Integer, primary_key=True, index=True)

    # NOTE:
    # Keeping user_email for backward compatibility
    # New code should prefer user_id if/when added
    user_email = Column(String(255), nullable=False, index=True)

    balance = Column(Float, nullable=False, default=0.0)
    currency = Column(String(12), nullable=False, default="INR")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


# =====================================================
# WALLET TRANSACTIONS (LEDGER / SOURCE OF TRUTH)
# =====================================================

class WalletTransaction(Base):
    """
    Wallet ledger (source of truth).

    Rules:
    - amount > 0  => credit
    - amount < 0  => debit
    - CLOSED system (no bank / broker movement)

    Allowed reasons (enforce in service / routes layer):
    - referral_reward
    - promo_credit
    - refund_credit
    - help_compensation
    - admin_adjustment
    """
    __tablename__ = "wallet_transactions"

    id = Column(Integer, primary_key=True, index=True)

    user_email = Column(String(255), nullable=False, index=True)

    # Reference for idempotency / audit (optional but recommended)
    reference_id = Column(String(128), nullable=True, index=True)

    amount = Column(Float, nullable=False, default=0.0)

    reason = Column(String(64), nullable=False)
    note = Column(Text, nullable=True)

    # Extra metadata if needed by rewards / support modules
    meta = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint(
            "reference_id",
            name="uq_wallet_reference_id",
        ),
    )
