

#webhooks_routtes.py


from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter(
    prefix="/webhooks",
    tags=["Webhooks"],
)

@router.post("/razorpay")
async def razorpay_webhook(request: Request):
    return JSONResponse(
        status_code=200,
        content={"status": "ok"}
    )
