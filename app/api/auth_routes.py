# #auth_routes.py

# from fastapi import APIRouter, Depends, HTTPException, status
# from pydantic import BaseModel, EmailStr
# from sqlalchemy.orm import Session

# from app.db import get_db
# from app.services.auth_service import (
#     register_user,
#     authenticate_user,
#     create_password_reset,
#     reset_password,
# )
# from app.dependencies.auth import get_current_user
# from app.models.user import User
# from app.models.credential import Credential   # ✅ REQUIRED

# router = APIRouter(prefix="/auth", tags=["auth"])


# # =======================
# # SCHEMAS
# # =======================
# class RegisterPayload(BaseModel):
#     email: EmailStr
#     password: str
#     full_name: str | None = None


# class LoginPayload(BaseModel):
#     email: EmailStr
#     password: str


# class ForgotPasswordPayload(BaseModel):
#     email: EmailStr


# class ResetPasswordPayload(BaseModel):
#     token: str
#     new_password: str


# # =======================
# # REGISTER
# # =======================
# @router.post("/register", status_code=status.HTTP_201_CREATED)
# def register(payload: RegisterPayload, db: Session = Depends(get_db)):
#     user = register_user(db, payload.email, payload.password, payload.full_name)

#     if user == "DUPLICATE":
#         raise HTTPException(409, "Email already registered")

#     if user == "ERROR":
#         raise HTTPException(500, "Registration failed")

#     return {"ok": True, "message": "Registration successful"}


# # =======================
# # LOGIN
# # =======================
# @router.post("/login")
# def login(payload: LoginPayload, db: Session = Depends(get_db)):
#     token = authenticate_user(db, payload.email, payload.password)

#     if not token:
#         raise HTTPException(401, "Invalid email or password")

#     return {
#         "access_token": token,
#         "token_type": "Bearer",
#     }


# # =======================
# # CURRENT USER (FINAL SAFE)
# # =======================
# @router.get("/me")
# def me(
#     current_user: User = Depends(get_current_user),
#     db: Session = Depends(get_db),
# ):
#     cred = (
#         db.query(Credential)
#         .filter(Credential.user_id == current_user.id)
#         .first()
#     )

#     return {
#         "id": current_user.id,
#         "full_name": current_user.full_name,
#         "email": cred.email if cred else None,
#         "is_active": current_user.is_active,
#     }


# # =======================
# # FORGOT PASSWORD
# # =======================
# @router.post("/forgot-password")
# def forgot_password(payload: ForgotPasswordPayload, db: Session = Depends(get_db)):
#     create_password_reset(db, payload.email)
#     return {"ok": True}


# # =======================
# # RESET PASSWORD
# # =======================
# @router.post("/reset-password")
# def reset_password_api(payload: ResetPasswordPayload, db: Session = Depends(get_db)):
#     token = reset_password(db, payload.token, payload.new_password)

#     if not token:
#         raise HTTPException(400, "Invalid or expired reset token")

#     return {
#         "access_token": token,
#         "token_type": "Bearer",
#     }


# # =======================
# # LOGOUT
# # =======================
# @router.post("/logout")
# def logout():
#     return {"ok": True}




# auth_routes.py

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.auth_service import (
    register_user,
    authenticate_user,
    create_password_reset,
    reset_password,
)
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.models.credential import Credential

# 🔥 ADD THIS IMPORT
from app.services.mail_service import send_reset_email

router = APIRouter(prefix="/auth", tags=["auth"])


# =======================
# SCHEMAS
# =======================
class RegisterPayload(BaseModel):
    email: EmailStr
    password: str
    full_name: str | None = None


class LoginPayload(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordPayload(BaseModel):
    email: EmailStr


class ResetPasswordPayload(BaseModel):
    token: str
    new_password: str


# =======================
# REGISTER
# =======================
@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterPayload, db: Session = Depends(get_db)):
    user = register_user(db, payload.email, payload.password, payload.full_name)

    if user == "DUPLICATE":
        raise HTTPException(409, "Email already registered")

    if user == "ERROR":
        raise HTTPException(500, "Registration failed")

    return {"ok": True, "message": "Registration successful"}


# =======================
# LOGIN
# =======================
@router.post("/login")
def login(payload: LoginPayload, db: Session = Depends(get_db)):
    token = authenticate_user(db, payload.email, payload.password)

    if not token:
        raise HTTPException(401, "Invalid email or password")

    return {
        "access_token": token,
        "token_type": "Bearer",
    }


# =======================
# CURRENT USER
# =======================
@router.get("/me")
def me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cred = (
        db.query(Credential)
        .filter(Credential.user_id == current_user.id)
        .first()
    )

    return {
        "id": current_user.id,
        "full_name": current_user.full_name,
        "email": cred.email if cred else None,
        "is_active": current_user.is_active,
    }


# =======================
# FORGOT PASSWORD (SMTP ENABLED)
# =======================
@router.post("/forgot-password")
def forgot_password(
    payload: ForgotPasswordPayload,
    db: Session = Depends(get_db)
):
    token = create_password_reset(db, payload.email)

    if token:
        send_reset_email(payload.email, token)

    # 🔐 security best practice
    return {
        "message": "If this email exists, a password reset link has been sent"
    }


# =======================
# RESET PASSWORD
# =======================
@router.post("/reset-password")
def reset_password_api(payload: ResetPasswordPayload, db: Session = Depends(get_db)):
    token = reset_password(db, payload.token, payload.new_password)

    if not token:
        raise HTTPException(400, "Invalid or expired reset token")

    return {
        "access_token": token,
        "token_type": "Bearer",
    }


# =======================
# LOGOUT
# =======================
@router.post("/logout")
def logout():
    return {"ok": True}
