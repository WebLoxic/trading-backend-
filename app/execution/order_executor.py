import time
import redis
import logging

from app.execution.broker_adapter import place_order
from app.risk.risk_manager import RiskManager

# 🔥 NEW HOOKS
from app.journal.trade_journal import log_trade
from app.pnl.pnl_engine import update_equity

# =====================================================
# REDIS
# =====================================================
r = redis.Redis(decode_responses=True)

# =====================================================
# LOGGER
# =====================================================
log = logging.getLogger("order_execution_engine")
logging.basicConfig(level=logging.INFO)

# =====================================================
# STREAM KEYS
# =====================================================
ORDER_INTENT_STREAM = "order_intent_stream"
ORDER_EXIT_STREAM = "order_exit_stream"
EXECUTION_STREAM = "execution_stream"

# =====================================================
# RISK MANAGER
# =====================================================
risk_manager = RiskManager(capital=100000)

# =====================================================
# MAIN LOOP
# =====================================================
def run_order_execution_engine():
    log.info("⚙️ ORDER EXECUTION ENGINE STARTED")

    last_id_intent = "0"
    last_id_exit = "0"

    while True:
        try:
            data = r.xread(
                {
                    ORDER_INTENT_STREAM: last_id_intent,
                    ORDER_EXIT_STREAM: last_id_exit
                },
                block=1000,
                count=5
            )

            for stream, entries in data:
                for msg_id, payload in entries:

                    # =================================================
                    # ENTRY ORDERS
                    # =================================================
                    if stream == ORDER_INTENT_STREAM:
                        last_id_intent = msg_id

                        ltp = float(r.get(f"ltp:{payload['token']}") or 0)
                        if ltp <= 0:
                            continue

                        result = place_order(
                            payload["token"],
                            payload["side"],
                            int(payload["qty"]),
                            ltp
                        )

                        # 📒 TRADE JOURNAL (ENTRY)
                        log_trade({
                            "token": payload["token"],
                            "tf": payload.get("tf"),
                            "side": payload["side"],
                            "qty": payload["qty"],
                            "price": result["price"],
                            "type": "ENTRY",
                            "reason": payload.get("reason", "")
                        })

                        r.xadd(EXECUTION_STREAM, {
                            **result,
                            "type": "ENTRY",
                            "token": payload["token"],
                            "tf": payload.get("tf"),
                            "time": int(time.time())
                        })

                        log.info(
                            "✅ ENTRY EXECUTED | token=%s side=%s qty=%s price=%.2f",
                            payload["token"],
                            payload["side"],
                            payload["qty"],
                            result["price"]
                        )

                    # =================================================
                    # EXIT ORDERS (SL / TARGET / FORCE EXIT)
                    # =================================================
                    elif stream == ORDER_EXIT_STREAM:
                        last_id_exit = msg_id

                        ltp = float(r.get(f"ltp:{payload['token']}") or 0)
                        if ltp <= 0:
                            continue

                        result = place_order(
                            payload["token"],
                            payload["side"],
                            int(payload["qty"]),
                            ltp
                        )

                        # 🧮 PnL CALCULATION
                        entry_price = float(payload.get("entry_price", result["price"]))
                        pnl = (ltp - entry_price) * result["qty"]

                        # 🔐 RISK MANAGER CALLBACK
                        if pnl < 0:
                            risk_manager.record_loss(abs(pnl))

                        # 📈 EQUITY UPDATE
                        update_equity(pnl)

                        # 📒 TRADE JOURNAL (EXIT)
                        log_trade({
                            "token": payload["token"],
                            "tf": payload.get("tf"),
                            "side": payload["side"],
                            "qty": payload["qty"],
                            "price": result["price"],
                            "pnl": pnl,
                            "type": "EXIT",
                            "reason": payload.get("reason", "EXIT")
                        })

                        r.xadd(EXECUTION_STREAM, {
                            **result,
                            "type": "EXIT",
                            "token": payload["token"],
                            "tf": payload.get("tf"),
                            "pnl": pnl,
                            "time": int(time.time())
                        })

                        log.info(
                            "🏁 EXIT EXECUTED | token=%s side=%s qty=%s pnl=%.2f",
                            payload["token"],
                            payload["side"],
                            payload["qty"],
                            pnl
                        )

        except Exception:
            log.exception("🔥 ORDER EXECUTION ERROR")
            time.sleep(1)

# =====================================================
# ENTRY POINT
# =====================================================
if __name__ == "__main__":
    run_order_execution_engine()
