

#exit_rules.py


def check_exit(
    *,
    side: str,
    entry_price: float,
    ltp: float,
    sl_pct: float,
    target_pct: float
):
    """
    Returns: SL / TARGET / None
    """

    if side == "BUY":
        if ltp <= entry_price * (1 - sl_pct):
            return "SL"
        if ltp >= entry_price * (1 + target_pct):
            return "TARGET"

    if side == "SELL":
        if ltp >= entry_price * (1 + sl_pct):
            return "SL"
        if ltp <= entry_price * (1 - target_pct):
            return "TARGET"

    return None
