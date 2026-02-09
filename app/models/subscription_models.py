
#subscription_models.py 


from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime,
    ForeignKey, Numeric, Text
)
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.database import Base


# =====================================================
# 1️⃣ SubscriptionPlan – WHAT YOU SELL
# =====================================================

class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"

    id = Column(Integer, primary_key=True, index=True)

    key_name = Column(String(50), unique=True, nullable=False)
    title = Column(String(100), nullable=False)   # ✅ MATCHES DB

    price = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(10), default="INR")

    duration_days = Column(Integer, nullable=False)

    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    # relations
    subscriptions = relationship(
        "UserSubscription",
        back_populates="plan",
        lazy="select"
    )


# =====================================================
# 2️⃣ UserSubscription – WHO HAS ACCESS
# =====================================================

class UserSubscription(Base):
    __tablename__ = "user_subscriptions"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan_id = Column(Integer, ForeignKey("subscription_plans.id"), nullable=False)

    status = Column(
        String(20),
        default="active"
        # active | expired | cancelled | paused
    )

    start_at = Column(DateTime, nullable=False)
    end_at = Column(DateTime, nullable=False)

    activated_by = Column(String(20), default="system")
    # system | admin

    cancel_reason = Column(Text, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # relations
    plan = relationship("SubscriptionPlan", back_populates="subscriptions")
    payments = relationship("SubscriptionPayment", back_populates="subscription")
    events = relationship(
    "SubscriptionEvent",
    back_populates="subscription",
    cascade="all, delete-orphan",
    order_by="SubscriptionEvent.created_at.desc()",
)



# =====================================================
# 3️⃣ SubscriptionPayment – MONEY PROOF (RAZORPAY)
# =====================================================

class SubscriptionPayment(Base):
    __tablename__ = "subscription_payments"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan_id = Column(Integer, ForeignKey("subscription_plans.id"), nullable=False)
    subscription_id = Column(
        Integer, ForeignKey("user_subscriptions.id"), nullable=True
    )

    amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(10), default="INR")

    mobile_number = Column(String(20), nullable=True)

    razorpay_order_id = Column(String(100), unique=True, nullable=False)
    razorpay_payment_id = Column(String(100), unique=True, nullable=True)
    razorpay_signature = Column(String(255), nullable=True)

    status = Column(
        String(20),
        default="created"
        # created | paid | failed | refunded
    )

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # relations
    subscription = relationship("UserSubscription", back_populates="payments")


# =====================================================
# 4️⃣ SubscriptionEvent – AUDIT / HISTORY
# =====================================================

class SubscriptionEvent(Base):
    __tablename__ = "subscription_events"

    id = Column(Integer, primary_key=True, index=True)

    subscription_id = Column(
        Integer, ForeignKey("user_subscriptions.id"), nullable=False
    )

    event_type = Column(String(30), nullable=False)
    # activated | extended | cancelled | expired | plan_changed | payment_linked

    event_by = Column(String(20), default="system")
    # system | admin

    remarks = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    # relations
    subscription = relationship("UserSubscription", back_populates="events")
