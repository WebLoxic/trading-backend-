
#razorpay_service.py 

import hmac
import hashlib
import os
import json
from fastapi import HTTPException, status


RAZORPAY_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET")


# =====================================================
# 🔐 Verify Razorpay Webhook Signature
# =====================================================

def verify_razorpay_signature(
    payload: bytes,
    received_signature: str
):
    """
    Verify Razorpay webhook signature
    This MUST pass before any subscription activation
    """

    if not RAZORPAY_WEBHOOK_SECRET:
        raise RuntimeError("RAZORPAY_WEBHOOK_SECRET not set in environment")

    if not received_signature:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing Razorpay signature"
        )

    generated_signature = hmac.new(
        RAZORPAY_WEBHOOK_SECRET.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(generated_signature, received_signature):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Razorpay webhook signature"
        )

    return True


# =====================================================
# 🔍 Extract Payment Info from Webhook Payload
# =====================================================

def extract_payment_data(payload: bytes):
    """
    Extract required payment fields from Razorpay webhook
    """

    try:
        data = json.loads(payload.decode("utf-8"))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid webhook payload"
        )

    event = data.get("event")
    payment_entity = data.get("payload", {}).get("payment", {}).get("entity", {})

    if not payment_entity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payment entity missing in webhook"
        )

    return {
        "event": event,
        "razorpay_order_id": payment_entity.get("order_id"),
        "razorpay_payment_id": payment_entity.get("id"),
        "amount": payment_entity.get("amount") / 100,  # paise → rupees
        "currency": payment_entity.get("currency"),
        "status": payment_entity.get("status")
    }
