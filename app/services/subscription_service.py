
#subscription_service.py 

from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.subscription_models import (
    SubscriptionPlan,
    UserSubscription,
    SubscriptionPayment,
    SubscriptionEvent,
)

# =========================================================
# 🔹 PLAN SERVICES
# =========================================================

def get_active_plans(db: Session):
    """
    Get all active subscription plans
    """
    return (
        db.query(SubscriptionPlan)
        .filter(SubscriptionPlan.is_active == True)
        .all()
    )


# =========================================================
# 🔹 USER SUBSCRIPTION SERVICES
# =========================================================

def get_user_active_subscription(db: Session, user_id: int):
    """
    Get user's current active subscription
    """
    return (
        db.query(UserSubscription)
        .filter(
            UserSubscription.user_id == user_id,
            UserSubscription.status == "active",
            UserSubscription.end_at > datetime.utcnow(),
        )
        .order_by(UserSubscription.end_at.desc())
        .first()
    )


def create_subscription_after_payment(
    db: Session,
    user_id: int,
    plan: SubscriptionPlan,
    billing_cycle: str,
    activated_by: str = "system",
):
    """
    Create subscription ONLY after successful payment (webhook)
    """

    # Expire existing active subscription (business rule)
    active_sub = get_user_active_subscription(db, user_id)
    if active_sub:
        active_sub.status = "expired"
        active_sub.updated_at = datetime.utcnow()

    start_at = datetime.utcnow()
    end_at = start_at + timedelta(days=plan.duration_days)

    subscription = UserSubscription(
        user_id=user_id,
        plan_id=plan.id,
        billing_cycle=billing_cycle,
        status="active",
        start_at=start_at,
        end_at=end_at,
        activated_by=activated_by,
    )

    db.add(subscription)
    db.commit()
    db.refresh(subscription)

    log_subscription_event(
        db=db,
        subscription_id=subscription.id,
        event_type="activated",
        event_by=activated_by,
        remarks="Subscription activated after successful payment",
    )

    return subscription


# =========================================================
# 🔹 PAYMENT SERVICES
# =========================================================

def create_payment_record(
    db: Session,
    user_id: int,
    plan_id: int,
    amount: float,
    mobile_number: str,
    razorpay_order_id: str,
):
    """
    Create payment record before Razorpay checkout
    """
    payment = SubscriptionPayment(
        user_id=user_id,
        plan_id=plan_id,
        amount=amount,
        mobile_number=mobile_number,
        razorpay_order_id=razorpay_order_id,
        status="created",
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


def mark_payment_paid(
    db: Session,
    razorpay_order_id: str,
    razorpay_payment_id: str,
    razorpay_signature: str,
):
    """
    Mark payment as PAID (idempotent)
    """
    payment = (
        db.query(SubscriptionPayment)
        .filter(SubscriptionPayment.razorpay_order_id == razorpay_order_id)
        .first()
    )

    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment record not found",
        )

    if payment.status == "paid":
        return payment  # webhook retry safe

    payment.status = "paid"
    payment.razorpay_payment_id = razorpay_payment_id
    payment.razorpay_signature = razorpay_signature
    payment.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(payment)
    return payment


def get_user_payments(db: Session, user_id: int):
    """
    Get all subscription payments of a user
    """
    return (
        db.query(SubscriptionPayment)
        .filter(SubscriptionPayment.user_id == user_id)
        .order_by(SubscriptionPayment.created_at.desc())
        .all()
    )


# =========================================================
# 🔹 ADMIN SUBSCRIPTION ACTIONS
# =========================================================

def cancel_subscription(
    db: Session,
    subscription_id: int,
    reason: str,
    admin_id: int,
):
    subscription = db.query(UserSubscription).get(subscription_id)
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found",
        )

    subscription.status = "cancelled"
    subscription.cancel_reason = reason
    subscription.cancelled_at = datetime.utcnow()
    subscription.updated_at = datetime.utcnow()

    db.commit()

    log_subscription_event(
        db=db,
        subscription_id=subscription_id,
        event_type="cancelled",
        event_by="admin",
        remarks=reason,
    )

    return subscription


def extend_subscription(
    db: Session,
    subscription_id: int,
    extra_days: int,
    admin_id: int,
):
    subscription = db.query(UserSubscription).get(subscription_id)
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found",
        )

    subscription.end_at += timedelta(days=extra_days)
    subscription.updated_at = datetime.utcnow()

    db.commit()

    log_subscription_event(
        db=db,
        subscription_id=subscription_id,
        event_type="extended",
        event_by="admin",
        remarks=f"Extended by {extra_days} days",
    )

    return subscription


def change_subscription_plan(
    db: Session,
    subscription_id: int,
    new_plan: SubscriptionPlan,
    admin_id: int,
):
    subscription = db.query(UserSubscription).get(subscription_id)
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found",
        )

    subscription.plan_id = new_plan.id
    subscription.updated_at = datetime.utcnow()

    db.commit()

    log_subscription_event(
        db=db,
        subscription_id=subscription_id,
        event_type="plan_changed",
        event_by="admin",
        remarks=f"Changed to plan {new_plan.key_name}",
    )

    return subscription


# =========================================================
# 🔹 ADMIN QUERY SERVICES
# =========================================================

def admin_list_all_subscriptions(db: Session):
    """
    Admin: list all subscriptions
    """
    return (
        db.query(UserSubscription)
        .order_by(UserSubscription.created_at.desc())
        .all()
    )


def admin_get_subscription_by_id(db: Session, subscription_id: int):
    """
    Admin: get single subscription
    """
    subscription = (
        db.query(UserSubscription)
        .filter(UserSubscription.id == subscription_id)
        .first()
    )

    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found",
        )

    return subscription


def admin_get_subscription_events(db: Session, subscription_id: int):
    """
    Admin: subscription audit trail
    """
    return (
        db.query(SubscriptionEvent)
        .filter(SubscriptionEvent.subscription_id == subscription_id)
        .order_by(SubscriptionEvent.created_at.desc())
        .all()
    )


# =========================================================
# 🔹 EVENT / AUDIT
# =========================================================

def log_subscription_event(
    db: Session,
    subscription_id: int,
    event_type: str,
    event_by: str,
    remarks: str | None = None,
):
    event = SubscriptionEvent(
        subscription_id=subscription_id,
        event_type=event_type,
        event_by=event_by,
        remarks=remarks,
    )
    db.add(event)
    db.commit()
