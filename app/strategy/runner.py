

#runner.py 

import asyncio
import logging
from datetime import datetime

from app.strategy.context import MarketContext
from app.strategy.ml_adapter import ml_predict
from app.strategy.sentiment_adapter import sentiment_score
from app.strategy.strategy_registry import STRATEGY_REGISTRY

from app.services.market_cache import market_cache
from app.services.signal_broadcaster import broadcaster

from app.guards.kill_switch import kill_switch
from app.guards.cpu_guard import cpu_guard

# 🔥 AUTO TRADE
from app.trading.auto_trade_executor import AutoTradeExecutor
from app.trading.trade_mode_guard import is_auto_mode
from app.trading.strategy_trade_guard import is_strategy_auto_enabled

log = logging.getLogger("strategy.runner")


class StrategyRunner:
    """
    Live strategy runner (always-on worker)

    Responsibilities:
    - Read live market snapshot
    - Run ML + Sentiment adapters
    - Call StrategyEngine (via registry)
    - Broadcast signals
    - Trigger auto-trade if enabled
    """

    def __init__(
        self,
        token: int,
        timeframe: str,
        user_id: int,
        strategy_key: str = "ML_SENTIMENT_V1",
    ):
        self.token = token
        self.timeframe = timeframe
        self.user_id = user_id
        self.strategy_key = strategy_key
        self.active = True

        # ---------------- STRATEGY REGISTRY ----------------
        if strategy_key not in STRATEGY_REGISTRY:
            raise ValueError(f"Invalid strategy_key: {strategy_key}")

        cfg = STRATEGY_REGISTRY[strategy_key]

        if not cfg.get("enabled", False):
            raise ValueError(f"Strategy disabled: {strategy_key}")

        self.engine = cfg["engine"](version=cfg["version"])

        # Auto trade executor (broker interaction)
        self.executor = AutoTradeExecutor(user_id=user_id)

    async def run(self):
        log.info(
            "🚀 Strategy Runner START | token=%s | tf=%s | strategy=%s",
            self.token,
            self.timeframe,
            self.strategy_key,
        )

        while self.active:
            try:
                # ---------------- HARD STOPS ----------------
                if kill_switch.is_active() or not cpu_guard.allow():
                    await asyncio.sleep(1)
                    continue

                # ---------------- MARKET DATA ----------------
                if not market_cache.is_fresh(self.token):
                    await asyncio.sleep(0.5)
                    continue

                data = market_cache.get(self.token)
                if not data or "ltp" not in data:
                    await asyncio.sleep(0.5)
                    continue

                # ---------------- CONTEXT ----------------
                context = MarketContext(
                    token=self.token,
                    timeframe=self.timeframe,
                    ltp=data["ltp"],
                    user_id=self.user_id,
                    timestamp=data.get("timestamp") or datetime.utcnow(),
                )

                # ---------------- ADAPTERS ----------------
                ml_trend = ml_predict(context.__dict__)
                sentiment = sentiment_score(context.__dict__)

                indicators = {
                    "ml_trend": ml_trend,
                    "sentiment": sentiment,
                }

                # ---------------- STRATEGY ENGINE ----------------
                payload = self.engine.run(
                    context=context,
                    indicators=indicators,
                )

                if not payload:
                    await asyncio.sleep(0.5)
                    continue

                # ---------------- BROADCAST ----------------
                await broadcaster.broadcast(payload)

                # ---------------- AUTO TRADE ----------------
                if (
                    is_auto_mode(self.user_id)
                    and is_strategy_auto_enabled(self.user_id, self.strategy_key)
                ):
                    try:
                        self.executor.execute(payload)
                    except Exception as e:
                        log.exception(
                            "❌ AUTO TRADE FAILED | token=%s | strategy=%s | err=%s",
                            self.token,
                            self.strategy_key,
                            e,
                        )

                # pacing
                await asyncio.sleep(1)

            except Exception:
                log.exception("🔥 STRATEGY RUNNER ERROR")
                await asyncio.sleep(1)

        log.info(
            "🛑 Strategy Runner STOP | token=%s | strategy=%s",
            self.token,
            self.strategy_key,
        )

    def stop(self):
        self.active = False
