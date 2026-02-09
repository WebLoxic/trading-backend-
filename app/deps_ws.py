
#deps_ws.py

from jose import jwt, JWTError
from fastapi import WebSocket
import os

SECRET_KEY = os.getenv("JWT_SECRET", "super_secret_key")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

async def ws_auth(ws: WebSocket):
    token = ws.query_params.get("token")

    if not token:
        await ws.close(code=4401)
        return None

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload  # { uid, sub, exp }
    except JWTError:
        await ws.close(code=4401)
        return None
