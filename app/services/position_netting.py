

#position_netting.py 

from decimal import Decimal

def apply_trade(position, side, qty, price):
    qty = Decimal(qty)
    price = Decimal(price)

    net_qty = Decimal(position["net_qty"])
    avg = Decimal(position["avg_price"])
    realized = Decimal(position["realized_pnl"])

    if side == "BUY":
        new_qty = net_qty + qty
        new_avg = (
            (avg * net_qty + price * qty) / new_qty
            if new_qty != 0 else price
        )
        return new_qty, new_avg, realized

    else:  # SELL
        realized += (price - avg) * qty
        new_qty = net_qty - qty

        if new_qty == 0:
            return Decimal(0), avg, realized

        return new_qty, avg, realized
