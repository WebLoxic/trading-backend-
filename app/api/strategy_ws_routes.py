# app/api/strategy_ws_routes.py

"""
strategy_ws_routes.py
---------------------
WebSocket endpoint for START / STOP strategy execution.

This is the CONTROL PLANE.
Signals are delivered via /ws/signals (DATA PLANE).
"""

import asyncio
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.strategy.runner import StrategyRunner
from app.guards.kill_switch import kill_switch

log = logging.getLogger("strategy.ws")

router = APIRouter(
    prefix="/ws/strategy",
    tags=["Strategy-Control"]
)


@router.websocket("")
async def strategy_ws(websocket: WebSocket):
    await websocket.accept()
    log.info("🧠 Strategy Control WS connected")

    # token -> StrategyRunner
    runners: dict[int, StrategyRunner] = {}

    try:
        while True:
            msg = await websocket.receive_json()

            action = msg.get("action")
            token = msg.get("token")
            timeframe = msg.get("timeframe", "1m")
            user_id = msg.get("user_id")
            strategy_key = msg.get("strategy_key", "ML_SENTIMENT_V1")

            if not action or not token or not user_id:
                await websocket.send_json({"error": "INVALID_PAYLOAD"})
                continue

            # ================= START STRATEGY =================
            if action == "START":
                if kill_switch.is_active():
                    await websocket.send_json({
                        "error": "STRATEGY_DISABLED_BY_KILL_SWITCH"
                    })
                    continue

                if token in runners:
                    await websocket.send_json({
                        "status": "ALREADY_RUNNING",
                        "token": token
                    })
                    continue

                runner = StrategyRunner(
                    token=token,
                    timeframe=timeframe,
                    user_id=user_id,
                    strategy_key=strategy_key
                )

                runners[token] = runner
                asyncio.create_task(runner.run())

                log.info(
                    "▶️ Strategy STARTED | token=%s | user=%s | strategy=%s",
                    token, user_id, strategy_key
                )

                await websocket.send_json({
                    "status": "STARTED",
                    "token": token,
                    "timeframe": timeframe,
                    "strategy": strategy_key
                })

            # ================= STOP STRATEGY =================
            elif action == "STOP":
                runner = runners.get(token)

                if not runner:
                    await websocket.send_json({
                        "status": "NOT_RUNNING",
                        "token": token
                    })
                    continue

                runner.stop()
                del runners[token]

                log.info("⏹️ Strategy STOPPED | token=%s", token)

                await websocket.send_json({
                    "status": "STOPPED",
                    "token": token
                })

            else:
                await websocket.send_json({
                    "error": "UNKNOWN_ACTION"
                })

    except WebSocketDisconnect:
        log.info("🔴 Strategy Control WS disconnected")

    except Exception as e:
        log.exception(f"❌ Strategy Control WS error: {e}")

    finally:
        # Cleanup all running strategies
        for runner in runners.values():
            runner.stop()

        runners.clear()
        log.info("🧹 Strategy Control WS cleanup complete")
