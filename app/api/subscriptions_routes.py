

#subscriptions_routes.py 

from fastapi import APIRouter, Depends, HTTPException, Query
import traceback
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timedelta, timezone
from app.db.database import get_db
from app.dependencies.auth import get_current_user, require_admin
from app.models.user import User
from app.dependencies.auth import require_admin
from app.models.subscription_models import SubscriptionPlan
from app.models.subscription_models import UserSubscription , SubscriptionEvent
from sqlalchemy.orm import Session, joinedload
from app.services.subscription_service import (
    get_active_plans,
    get_user_active_subscription,
    create_payment_record,
    mark_payment_paid,
    create_subscription_after_payment,
    cancel_subscription,
    extend_subscription,
    change_subscription_plan,
    log_subscription_event,
    get_user_payments,
    admin_list_all_subscriptions,
    admin_get_subscription_by_id,
    admin_get_subscription_events,
)

from app.services.razorpay_service import (
    verify_razorpay_signature,
    extract_payment_data,
)

router = APIRouter(
    prefix="/subscriptions",
    tags=["Subscriptions"]
)


# =====================================================
# 👤 USER APIs
# =====================================================

@router.get("/plans")
def list_plans(db: Session = Depends(get_db)):
    """List all active subscription plans"""
    return get_active_plans(db)


@router.get("/me")
def my_subscription(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get current user's active subscription"""
    sub = get_user_active_subscription(db, current_user.id)
    return sub or {"status": "no_active_subscription"}


@router.post("/purchase")
def purchase_subscription(
    plan_id: int,
    billing_cycle: str,
    mobile_number: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create Razorpay order + payment record
    (NO subscription activation here)
    """

    plan = db.query(SubscriptionPlan).get(plan_id)
    if not plan or not plan.is_active:
        raise HTTPException(status_code=400, detail="Invalid subscription plan")

    # Razorpay order creation (dummy placeholder)
    order_id = f"order_{current_user.id}_{int(datetime.utcnow().timestamp())}"

    create_payment_record(
        db=db,
        user_id=current_user.id,
        plan_id=plan.id,
        amount=plan.price,
        mobile_number=mobile_number,
        razorpay_order_id=order_id,
    )

    return {
        "order_id": order_id,
        "amount": plan.price,
        "currency": plan.currency,
    }


@router.get("/payments")
def my_payments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List user's subscription payments"""
    return get_user_payments(db, current_user.id)




# =====================================================
# 🧑‍💼 ADMIN APIs
# =====================================================

# all subscriptions list 


@router.get("/", summary="Admin List User Subscriptions")
def admin_list_subscriptions(db: Session = Depends(get_db)):
    try:
        subs = (
            db.query(UserSubscription)
            .options(
                joinedload(UserSubscription.plan),
                joinedload(UserSubscription.payments),
            )
            .all()
        )

        data = []

        for sub in subs:
            latest_payment = sub.payments[-1] if sub.payments else None

            data.append({
                "subscription_id": sub.id,
                "user_id": sub.user_id,

                "plan_id": sub.plan_id,
                "plan_title": sub.plan.title if sub.plan else None,
                "plan_price": float(sub.plan.price) if sub.plan else None,

                "status": sub.status,
                "start_at": sub.start_at.isoformat(),
                "end_at": sub.end_at.isoformat(),

                "payment_status": latest_payment.status if latest_payment else "unpaid",
                "razorpay_order_id": latest_payment.razorpay_order_id if latest_payment else None,
                "razorpay_payment_id": latest_payment.razorpay_payment_id if latest_payment else None,
            })

        return {
            "status": True,
            "count": len(data),
            "data": data
        }

    except Exception as e:
        print("ADMIN SUBSCRIPTION ERROR:", e)
        raise HTTPException(status_code=500, detail=str(e))



# admin can see the specfic user subscriptions 



@router.get(
    "/admin/subscriptions/{subscription_id}",
    summary="Admin View Single Subscription"
)
def admin_view_subscription(
    subscription_id: int,
    db: Session = Depends(get_db),
):
    try:
        sub = (
            db.query(UserSubscription)
            .options(
                joinedload(UserSubscription.plan),
                joinedload(UserSubscription.payments),
            )
            .filter(UserSubscription.id == subscription_id)
            .first()
        )

        if not sub:
            raise HTTPException(
                status_code=404,
                detail="Subscription not found"
            )

        latest_payment = sub.payments[-1] if sub.payments else None

        return {
            "status": True,
            "data": {
                "subscription_id": sub.id,
                "user_id": sub.user_id,

                "plan_id": sub.plan_id,
                "plan_title": sub.plan.title if sub.plan else None,
                "plan_price": float(sub.plan.price) if sub.plan else None,

                "status": sub.status,
                "start_at": sub.start_at,
                "end_at": sub.end_at,

                "payment_status": latest_payment.status if latest_payment else "unpaid",
                "razorpay_order_id": latest_payment.razorpay_order_id if latest_payment else None,
                "razorpay_payment_id": latest_payment.razorpay_payment_id if latest_payment else None,
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        print("ADMIN VIEW SUB ERROR:", e)
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch subscription"
        )



#admin can cancel the subscriptions plan 



@router.post(
    "/admin/subscriptions/{subscription_id}/cancel",
    summary="Admin Cancel Subscription"
)
def admin_cancel_subscription(
    subscription_id: int,
    reason: str | None = Query(None),
    db: Session = Depends(get_db),
):
    try:
        sub = (
            db.query(UserSubscription)
            .filter(UserSubscription.id == subscription_id)
            .first()
        )

        if not sub:
            raise HTTPException(
                status_code=404,
                detail="Subscription not found"
            )

        if sub.status == "cancelled":
            return {
                "status": False,
                "message": "Subscription already cancelled"
            }

        sub.status = "cancelled"
        sub.cancel_reason = reason
        sub.cancelled_at = datetime.utcnow()

        db.commit()
        db.refresh(sub)

        return {
            "status": True,
            "message": "Subscription cancelled successfully",
            "subscription_id": sub.id,
            "cancel_reason": sub.cancel_reason,
            "cancelled_at": sub.cancelled_at
        }

    except HTTPException:
        raise
    except Exception as e:
        print("ADMIN CANCEL SUB ERROR:", e)
        raise HTTPException(
            status_code=500,
            detail="Failed to cancel subscription"
        )


# admin can extend canceled and subscriptions plan of specific user 



@router.post(
    "/admin/subscriptions/{subscription_id}/extend",
    summary="Admin Extend Subscription"
)
def admin_extend_subscription(
    subscription_id: int,
    days: int = Query(..., gt=0),
    db: Session = Depends(get_db),
):
    try:
        sub = (
            db.query(UserSubscription)
            .filter(UserSubscription.id == subscription_id)
            .first()
        )

        if not sub:
            raise HTTPException(
                status_code=404,
                detail="Subscription not found"
            )

        now = datetime.now(timezone.utc)

        base_date = sub.end_at if sub.end_at and sub.end_at > now else now
        sub.end_at = base_date + timedelta(days=days)

        if sub.status == "expired":
            sub.status = "active"

        db.commit()
        db.refresh(sub)

        return {
            "status": True,
            "message": "Subscription extended successfully",
            "subscription_id": sub.id,
            "extended_days": days,
            "new_end_at": sub.end_at,
        }

    except HTTPException:
        raise
    except Exception as e:
        print("ADMIN EXTEND SUB ERROR:", e)
        raise HTTPException(
            status_code=500,
            detail="Failed to extend subscription"
        )



# admin can manage the subscriptions plan upgrade and downgrade 


@router.post(
    "/admin/subscriptions/{subscription_id}/change-plan",
    summary="Admin Change Subscription Plan"
)
def admin_change_subscription_plan(
    subscription_id: int,
    new_plan_id: int = Query(...),
    db: Session = Depends(get_db),
):
    try:
        # 1️⃣ Fetch subscription
        sub = (
            db.query(UserSubscription)
            .options(joinedload(UserSubscription.plan))
            .filter(UserSubscription.id == subscription_id)
            .first()
        )

        if not sub:
            raise HTTPException(404, "Subscription not found")

        # 2️⃣ Cancelled guard
        if sub.status == "cancelled":
            raise HTTPException(
                status_code=400,
                detail="Cancelled subscription cannot change plan"
            )

        # 3️⃣ Fetch new plan
        new_plan = (
            db.query(SubscriptionPlan)
            .filter(
                SubscriptionPlan.id == new_plan_id,
                SubscriptionPlan.is_active == True
            )
            .first()
        )

        if not new_plan:
            raise HTTPException(404, "New plan not found or inactive")

        # 4️⃣ Same plan guard
        if sub.plan_id == new_plan.id:
            raise HTTPException(
                status_code=400,
                detail="Subscription already on this plan"
            )

        # 5️⃣ Change plan
        now = datetime.now(timezone.utc)

        sub.plan_id = new_plan.id
        sub.start_at = now
        sub.end_at = now + timedelta(days=new_plan.duration_days)

        # expired → active
        if sub.status == "expired":
            sub.status = "active"

        db.commit()
        db.refresh(sub)

        return {
            "status": True,
            "message": "Subscription plan changed successfully",
            "subscription_id": sub.id,
            "old_plan_id": sub.plan.id,
            "new_plan_id": new_plan.id,
            "new_plan_title": new_plan.title,
            "new_end_at": sub.end_at,
        }

    except HTTPException:
        raise
    except Exception as e:
        print("ADMIN CHANGE PLAN ERROR:", e)
        raise HTTPException(
            status_code=500,
            detail="Failed to change subscription plan"
        )




# subscriptions reactivate plan for specific user

@router.post(
    "/admin/subscriptions/{subscription_id}/reactivate",
    summary="Admin Reactivate Cancelled Subscription"
)
def admin_reactivate_subscription(
    subscription_id: int,
    db: Session = Depends(get_db),
):
    try:
        sub = (
            db.query(UserSubscription)
            .filter(UserSubscription.id == subscription_id)
            .first()
        )

        if not sub:
            raise HTTPException(404, "Subscription not found")

        if sub.status != "cancelled":
            raise HTTPException(
                status_code=400,
                detail="Only cancelled subscriptions can be reactivated"
            )

        now = datetime.now(timezone.utc)

        sub.status = "active"
        sub.start_at = now

        db.commit()
        db.refresh(sub)

        return {
            "status": True,
            "message": "Subscription reactivated successfully",
            "subscription_id": sub.id,
            "new_status": sub.status,
            "start_at": sub.start_at,
            "end_at": sub.end_at,
        }

    except HTTPException:
        raise
    except Exception as e:
        print("ADMIN REACTIVATE ERROR:", e)
        raise HTTPException(
            status_code=500,
            detail="Failed to reactivate subscription"
        )


# subscriptions statement


@router.get(
    "/admin/subscriptions/{subscription_id}/events",
    tags=["Subscriptions"],
)
def get_subscription_events_debug(
    subscription_id: int,
    db: Session = Depends(get_db),
):
    try:
        # 1️⃣ subscription exists check
        subscription = (
            db.query(UserSubscription)
            .filter(UserSubscription.id == subscription_id)
            .first()
        )

        if not subscription:
            return {
                "ok": False,
                "reason": "Subscription not found",
                "subscription_id": subscription_id,
            }

        # 2️⃣ events query (NO relationship, pure query)
        events = (
            db.query(SubscriptionEvent)
            .filter(SubscriptionEvent.subscription_id == subscription_id)
            .order_by(SubscriptionEvent.created_at.desc())
            .all()
        )

        return {
            "ok": True,
            "subscription_id": subscription_id,
            "count": len(events),
            "events": [
                {
                    "id": e.id,
                    "event_type": e.event_type,
                    "event_by": e.event_by,
                    "remarks": e.remarks,
                    "created_at": e.created_at,
                }
                for e in events
            ],
        }

    except SQLAlchemyError as e:
        return {
            "ok": False,
            "error_type": "SQLAlchemyError",
            "error": str(e),
            "trace": traceback.format_exc(),
        }

    except Exception as e:
        return {
            "ok": False,
            "error_type": "PythonException",
            "error": str(e),
            "trace": traceback.format_exc(),
        }
    


    