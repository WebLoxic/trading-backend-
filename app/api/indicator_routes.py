
#indicator_routes.py 

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

# ✅ USE CENTRAL REDIS CLIENT
from app.redis_client import _redis as r

router = APIRouter(prefix="/indicators", tags=["Indicators"])

# -------------------------
# Request Model
# -------------------------
class IndicatorToggle(BaseModel):
    token: int
    tf: str
    indicator: str


# -------------------------
# ACTIVATE INDICATOR
# -------------------------
@router.post("/activate")
def activate_indicator(req: IndicatorToggle):
    try:
        key = f"indicator:active:{req.token}:{req.tf}"
        r.sadd(key, req.indicator)

        return {
            "status": "activated",
            "token": req.token,
            "tf": req.tf,
            "indicator": req.indicator
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# -------------------------
# DEACTIVATE INDICATOR
# -------------------------
@router.post("/deactivate")
def deactivate_indicator(req: IndicatorToggle):
    try:
        key = f"indicator:active:{req.token}:{req.tf}"
        r.srem(key, req.indicator)

        return {
            "status": "deactivated",
            "token": req.token,
            "tf": req.tf,
            "indicator": req.indicator
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
