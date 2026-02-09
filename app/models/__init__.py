# app/models/__init__.py
"""
Central SQLAlchemy model registry.

Purpose:
- Import all model classes once
- Register tables with Base.metadata
- Allow: `from app.models import User, Credential, WalletBalance`
"""

# ---- AUTH ----
from app.models.user import User
from app.models.credential import Credential
from app.models.password_reset import PasswordReset

# ---- WALLET ----
from app.models.wallet_model import (
    WalletBalance,
    WalletTransaction,
)

# ---- OTHER DOMAINS (import ONLY if file exists) ----
from app.models.orders_model import Order
from app.models.plans_model import Plan
from app.models.audit_model import AuditLog
from app.models.notifications_model import Notification
from app.models.subscription_models import (
    SubscriptionPlan,
    UserSubscription,
    SubscriptionPayment,
    SubscriptionEvent,
)

__all__ = [
    # auth
    "User",
    "Credential",
    "PasswordReset",

    # wallet
    "WalletBalance",
    "WalletTransaction",

    # others
    "Order",
    "Plan",
    "SubscriptionPlan",
    "UserSubscription",
    "SubscriptionPayment",
    "SubscriptionEvent",
    "Reward",
    "AuditLog",
    "Notification",
]
