from kiteconnect import KiteConnect
import os

def get_kite():
    api_key = os.getenv("KITE_API_KEY")
    access_token = os.getenv("KITE_ACCESS_TOKEN")

    kite = KiteConnect(api_key=api_key)
    kite.set_access_token(access_token)
    return kite


def place_market_order(symbol, side, qty):
    kite = get_kite()

    return kite.place_order(
        variety=kite.VARIETY_REGULAR,
        exchange=kite.EXCHANGE_NSE,
        tradingsymbol=symbol,
        transaction_type=(
            kite.TRANSACTION_TYPE_BUY
            if side == "BUY"
            else kite.TRANSACTION_TYPE_SELL
        ),
        quantity=int(qty),
        product=kite.PRODUCT_MIS,
        order_type=kite.ORDER_TYPE_MARKET,
    )
