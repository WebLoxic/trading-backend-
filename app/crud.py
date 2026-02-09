

# app/crud.py

"""
FINAL PRODUCTION CRUD
Subscriptions, Rewards, Referrals, Leaderboard, Help
"""

from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.db import SessionLocal
from app import models

try:
    from dateutil.relativedelta import relativedelta
    _HAS_RELD = True
except ImportError:
    _HAS_RELD = False


# =================================================
# HELPERS
# =================================================
def _now() -> datetime:
    return datetime.utcnow()


def normalize_billing(billing: str) -> str:
    if not billing:
        return "monthly"
    b = billing.lower()
    if b in ("monthly", "month", "m"):
        return "monthly"
    if b in ("yearly", "annual", "y"):
        return "yearly"
    return "monthly"


def add_interval(dt: datetime, billing: str) -> datetime:
    if _HAS_RELD:
        return dt + (relativedelta(months=1) if billing == "monthly" else relativedelta(years=1))
    return dt + (timedelta(days=30) if billing == "monthly" else timedelta(days=365))


# =================================================
# SUBSCRIPTIONS CRUD (✔ FULL & SAFE)
# =================================================
def create_pending_subscription(
    user_id: int,
    plan_id: int,
    billing_cycle: str,
    meta: Optional[Dict[str, Any]] = None,
    db: Optional[Session] = None,
):
    session = db or SessionLocal()
    own = db is None

    try:
        sub = models.UserSubscription(
            user_id=user_id,
            plan_id=plan_id,
            billing_cycle=normalize_billing(billing_cycle),
            status="pending",
            meta=meta or {},
            created_at=_now(),
            updated_at=_now(),
        )
        session.add(sub)
        session.commit()
        session.refresh(sub)
        return sub
    finally:
        if own:
            session.close()


def activate_subscription(
    subscription_id: int,
    payment_id: str,
    provider: str = "razorpay",
    provider_payload: Optional[Dict[str, Any]] = None,
    db: Optional[Session] = None,
):
    session = db or SessionLocal()
    own = db is None

    try:
        sub = (
            session.query(models.UserSubscription)
            .filter(models.UserSubscription.id == subscription_id)
            .with_for_update()
            .first()
        )
        if not sub:
            return None

        sub.status = "active"
        sub.start_at = _now()
        sub.end_at = add_interval(sub.start_at, sub.billing_cycle)
        sub.external_payment_id = payment_id
        sub.updated_at = _now()

        meta = sub.meta or {}
        meta.update({
            "provider": provider,
            "provider_payload": provider_payload or {}
        })
        sub.meta = meta

        session.commit()
        session.refresh(sub)
        return sub
    finally:
        if own:
            session.close()


def get_active_subscription(user_id: int, db: Optional[Session] = None):
    session = db or SessionLocal()
    own = db is None

    try:
        now = _now()
        return (
            session.query(models.UserSubscription)
            .filter(
                models.UserSubscription.user_id == user_id,
                models.UserSubscription.status == "active",
                models.UserSubscription.start_at <= now,
                models.UserSubscription.end_at > now,
            )
            .order_by(desc(models.UserSubscription.end_at))
            .first()
        )
    finally:
        if own:
            session.close()


# 🔥 THIS WAS MISSING (ROOT CAUSE FIX)
def get_all_subscriptions(user_id: int, db: Session):
    return (
        db.query(models.UserSubscription)
        .filter(models.UserSubscription.user_id == user_id)
        .order_by(desc(models.UserSubscription.created_at))
        .all()
    )


# ---------------- ADMIN ----------------
def admin_list_subscriptions(
    status: Optional[str] = None,
    db: Optional[Session] = None,
):
    session = db or SessionLocal()
    own = db is None

    try:
        q = session.query(models.UserSubscription)
        if status:
            q = q.filter(models.UserSubscription.status == status)
        return q.order_by(desc(models.UserSubscription.created_at)).all()
    finally:
        if own:
            session.close()


def cancel_subscription(
    subscription_id: int,
    admin_note: Optional[str] = None,
    db: Optional[Session] = None,
):
    session = db or SessionLocal()
    own = db is None

    try:
        sub = (
            session.query(models.UserSubscription)
            .filter(models.UserSubscription.id == subscription_id)
            .with_for_update()
            .first()
        )
        if not sub:
            return None

        sub.status = "cancelled"
        sub.updated_at = _now()

        meta = sub.meta or {}
        if admin_note:
            meta["admin_note"] = admin_note
        sub.meta = meta

        session.commit()
        session.refresh(sub)
        return sub
    finally:
        if own:
            session.close()


# =================================================
# REWARDS CRUD
# =================================================
def list_rewards(db: Session):
    return (
        db.query(models.Reward)
        .filter(models.Reward.active == True)
        .order_by(desc(models.Reward.created_at))
        .all()
    )


def get_reward(db: Session, reward_id: int):
    return db.query(models.Reward).filter(models.Reward.id == reward_id).first()


def list_user_rewards(db: Session, user_id: int, active_only: bool = True):
    q = (
        db.query(models.UserReward)
        .join(models.Reward)
        .filter(models.UserReward.user_id == user_id)
    )
    if active_only:
        q = q.filter(models.Reward.active == True)
    return q.all()


def assign_reward_to_user(db: Session, user_id: int, reward_id: int):
    ur = models.UserReward(
        user_id=user_id,
        reward_id=reward_id,
        claimed=True,
        claimed_at=_now(),
        created_at=_now(),
    )
    db.add(ur)
    db.commit()
    db.refresh(ur)
    return ur


# =================================================
# REFERRALS
# =================================================
def list_user_referrals(db: Session, user_id: int):
    return (
        db.query(models.Referral)
        .filter(
            (models.Referral.referrer_id == user_id)
            | (models.Referral.referee_id == user_id)
        )
        .order_by(desc(models.Referral.created_at))
        .all()
    )


def assign_referral_reward(db: Session, referral_id: int, reward_id: Optional[int] = None):
    ref = (
        db.query(models.Referral)
        .filter(models.Referral.id == referral_id)
        .with_for_update()
        .first()
    )
    if not ref or ref.claimed:
        return None

    ref.claimed = True
    ref.claimed_at = _now()
    ref.reward_id = reward_id

    db.commit()
    db.refresh(ref)
    return ref


# =================================================
# LEADERBOARD
# =================================================
def get_leaderboard(db: Session):
    rows = (
        db.query(
            models.UserReward.user_id,
            func.count(models.UserReward.id).label("rewards_claimed"),
        )
        .group_by(models.UserReward.user_id)
        .order_by(desc(func.count(models.UserReward.id)))
        .all()
    )
    return [{"user_id": r.user_id, "rewards_claimed": r.rewards_claimed} for r in rows]


# =================================================
# HELP MODULE
# =================================================
def list_help_categories(db: Session):
    return db.query(models.HelpCategory).all()


def list_help_articles(db: Session, category_id: Optional[int] = None, active_only: bool = True):
    q = db.query(models.HelpArticle)
    if category_id:
        q = q.filter(models.HelpArticle.category_id == category_id)
    if active_only:
        q = q.filter(models.HelpArticle.is_active == True)
    return q.order_by(desc(models.HelpArticle.created_at)).all()


def get_help_article(db: Session, article_id: int):
    return db.query(models.HelpArticle).filter(models.HelpArticle.id == article_id).first()
