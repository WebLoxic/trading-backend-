
#auth_service.py 

import secrets
from datetime import datetime, timedelta

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import text

from app.models.user import User
from app.models.credential import Credential
from app.models.password_reset import PasswordReset   # 🔥 MISSING IMPORT (ADD THIS)

from app.security.password import hash_password, verify_password
from app.security.jwt import create_access_token


RESET_TOKEN_MINUTES = 30


# =================================================
# REGISTER
# =================================================
def register_user(db: Session, email: str, password: str, full_name: str | None):
    email = email.lower().strip()

    existing = db.query(Credential).filter(
        Credential.email == email
    ).first()
    if existing:
        return "DUPLICATE"

    try:
        user = User(
            full_name=full_name,
            is_active=True,
            created_at=datetime.utcnow(),
        )
        db.add(user)
        db.flush()

        cred = Credential(
            user_id=user.id,
            email=email,
            hashed_password=hash_password(password),
        )
        db.add(cred)

        db.commit()
        return user

    except Exception as e:
        db.rollback()
        print("REGISTER REAL ERROR >>>", e)
        return "ERROR"


# =================================================
# LOGIN  ✅ FINAL FIX
# =================================================
def authenticate_user(db: Session, email: str, password: str):
    email = email.lower().strip()

    cred = (
        db.query(Credential)
        .filter(Credential.email == email)
        .first()
    )
    if not cred:
        return None

    if not verify_password(password, cred.hashed_password):
        return None

    # ✅ MATCHES jwt.py SIGNATURE
    return create_access_token(
        cred.email,
        cred.user_id,
    )


# =================================================
# FORGOT PASSWORD
# =================================================
def create_password_reset(db: Session, email: str):
    # 🔥 STEP-1: find credential by email
    cred = db.query(Credential).filter(Credential.email == email).first()
    if not cred:
        return None

    user = db.query(User).filter(User.id == cred.user_id).first()
    if not user:
        return None

    now = datetime.utcnow()
    expiry = now + timedelta(minutes=30)
    new_token = secrets.token_urlsafe(32)

    existing = db.query(PasswordReset).filter(
        PasswordReset.user_id == user.id,
        PasswordReset.used == False
    ).first()

    if existing:
        # ♻️ REUSE existing reset
        existing.token = new_token
        existing.expires_at = expiry
    else:
        reset = PasswordReset(
            user_id=user.id,
            token=new_token,
            expires_at=expiry,
            used=False
        )
        db.add(reset)

    db.commit()
    return new_token


# =================================================
# RESET PASSWORD  ✅ FINAL FIX
# =================================================
def reset_password(db: Session, token: str, new_password: str):
    row = db.execute(
        text("""
            SELECT id, user_id
            FROM password_resets
            WHERE token = :token
              AND used = false
              AND expires_at > now()
        """),
        {"token": token},
    ).fetchone()

    if not row:
        return None

    cred = (
        db.query(Credential)
        .filter(Credential.user_id == row.user_id)
        .first()
    )
    if not cred:
        return None

    cred.hashed_password = hash_password(new_password)

    db.execute(
        text("UPDATE password_resets SET used = true WHERE id = :id"),
        {"id": row.id},
    )

    db.commit()

    return create_access_token(
        cred.email,
        cred.user_id,
    )




