

#zerodha_funds_routes.py

from fastapi import APIRouter
from fastapi.responses import RedirectResponse

router = APIRouter(
    prefix="/zerodha-payments",   # ✅ FIXED
    tags=["zerodha wallet"]
)

# =========================================
# 💰 ADD FUNDS → Zerodha Kite
# =========================================
@router.get("/add-funds")
def add_funds():
    return RedirectResponse(
        url="https://kite.zerodha.com/funds",
        status_code=302
    )

# =========================================
# 🏦 WITHDRAW FUNDS
# =========================================
@router.get("/withdraw")
def withdraw_funds():
    return RedirectResponse(
        url="https://kite.zerodha.com/funds",
        status_code=302
    )

# =========================================
# 🧪 HEALTH CHECK
# =========================================
@router.get("/health")
def payments_health():
    return {
        "status": "ok",
        "message": "Payments module working"
    }
