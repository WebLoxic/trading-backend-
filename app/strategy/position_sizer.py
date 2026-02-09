def calculate_qty(
    *,
    base_qty: int,
    sentiment_mode: str
):
    """
    Adjust position size based on sentiment risk
    """

    if sentiment_mode == "NO_TRADE":
        return 0

    if sentiment_mode == "CAUTION":
        return int(base_qty * 0.5)

    if sentiment_mode == "RISK_ON":
        return int(base_qty * 1.2)

    return base_qty
