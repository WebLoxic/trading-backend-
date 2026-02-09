

#exit_executor.py


import logging
from app.execution.broker_zerodha import place_market_order
from app.execution.position_store import clear_position

log = logging.getLogger("exit_executor")
logging.basicConfig(level=logging.INFO)

def exit_position(
    *,
    symbol,
    side,
    qty,
    reason
):
    """
    Market exit
    """

    exit_side = "SELL" if side == "BUY" else "BUY"

    try:
        order_id = place_market_order(
            symbol=symbol,
            side=exit_side,
            qty=qty
        )

        clear_position(symbol)

        log.info(
            "🏁 EXIT | %s %s qty=%s reason=%s order_id=%s",
            symbol, exit_side, qty, reason, order_id
        )

        return order_id

    except Exception:
        log.exception("🔥 EXIT FAILED")
        return None
