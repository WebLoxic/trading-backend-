
#auto_trade.py


AUTO_TRADE_ENABLED = False
CURRENT_POSITION = None

def toggle_auto_trade(state: bool):
    global AUTO_TRADE_ENABLED
    AUTO_TRADE_ENABLED = state
    return AUTO_TRADE_ENABLED

def handle_auto_trade(signal_payload):
    global CURRENT_POSITION

    if not AUTO_TRADE_ENABLED:
        return "AUTO MODE OFF"

    signal = signal_payload["signal"]

    if signal == "BUY" and CURRENT_POSITION is None:
        CURRENT_POSITION = "LONG"
        return "AUTO BUY ORDER TRIGGERED"

    if signal == "SELL" and CURRENT_POSITION == "LONG":
        CURRENT_POSITION = None
        return "AUTO SELL ORDER TRIGGERED"

    return "NO ACTION"
