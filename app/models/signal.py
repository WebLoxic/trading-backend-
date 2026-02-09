
#signal.py 

from pydantic import BaseModel
from typing import Dict, Any

class SignalPayload(BaseModel):
    signal: str           # BUY / SELL / HOLD
    ltp: float
    reason: Dict[str, Any]
    timestamp: str
