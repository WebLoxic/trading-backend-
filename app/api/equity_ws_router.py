
#equity_ws_routes.py

import asyncio
import json
import redis
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

r = redis.Redis(decode_responses=True)

router = APIRouter(prefix="/ws")

@router.websocket("/equity")
async def ws_equity(websocket: WebSocket):
    await websocket.accept()
    last_id = "0"

    try:
        while True:
            await asyncio.sleep(0.1)

            data = r.xread(
                {"equity_stream": last_id},
                block=100,
                count=5
            )

            for _, entries in data:
                for msg_id, payload in entries:
                    last_id = msg_id
                    await websocket.send_text(json.dumps(payload))

    except WebSocketDisconnect:
        pass
