
#razorpay.py 

import razorpay
import logging

from app.config import RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET


logger = logging.getLogger("razorpay_service")


def get_razorpay_client():
    """
    Returns Razorpay client instance
    """
    if not RAZORPAY_KEY_ID or not RAZORPAY_KEY_SECRET:
        logger.warning("Razorpay keys are missing (check .env)")
    return razorpay.Client(
        auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET)
    )


# 🔥 single shared client (recommended)
razorpay_client = get_razorpay_client()
