"""
ws_signals_routes.py
--------------------
WebSocket endpoint for live trading signals.

Purpose:
- Stream BUY / SELL / HOLD signals to UI
- Carry strength + explanation (WHY)
- Read-only channel (UI never sends commands here)

This is the DATA PLANE for signals.
"""

import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.signal_broadcaster import broadcaster

log = logging.getLogger("ws.signals")

router = APIRouter(
    prefix="/ws/signals",
    tags=["WS-Signals"]
)


@router.websocket("")
async def ws_signals(websocket: WebSocket):
    """
    WebSocket endpoint:
    ws://<host>/ws/signals

    UI receives:
    - BUY / SELL / HOLD
    - strength %
    - ML + Sentiment explanation
    """

    await websocket.accept()
    log.info("📡 Signal WS connected")

    # Register client with broadcaster
    queue = await broadcaster.subscribe()

    try:
        while True:
            # Wait for next signal from broadcaster
            signal_payload = await queue.get()

            # Push signal to UI
            await websocket.send_json(signal_payload)

    except WebSocketDisconnect:
        log.info("🔴 Signal WS disconnected")

    except Exception as e:
        log.exception(f"❌ Signal WS error: {e}")

    finally:
        # Cleanup subscription
        broadcaster.unsubscribe(queue)
        log.info("🧹 Signal WS cleanup done")
