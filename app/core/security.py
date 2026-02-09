

# app/core/security.py

from fastapi import Depends, HTTPException, status
from app.models.user import User
"""
⚠️ DEPRECATED MODULE (DO NOT ADD LOGIC HERE)

This file exists ONLY for backward compatibility.
All real logic lives in:
- app/security/password.py
- app/security/jwt.py
- app/dependencies/auth.py
"""

# =========================
# PASSWORD (re-export)
# =========================
from app.security.password import (
    hash_password,
    verify_password,
)

# =========================
# JWT (re-export)
# =========================
from app.security.jwt import (
    create_access_token,
    decode_token,
    JWT_SECRET,
    JWT_ALGORITHM,
)

# =========================
# AUTH DEPENDENCY (re-export)
# =========================
from app.dependencies.auth import get_current_user

# -------------------------
# Backward compatibility alias
# -------------------------
get_current_user_row = get_current_user





def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role not in ("admin", "superadmin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user
