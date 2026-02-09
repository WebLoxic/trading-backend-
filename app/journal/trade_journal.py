

#trade_journal.py


import json
import time
import uuid
import redis
import logging

log = logging.getLogger("trade_journal")
logging.basicConfig(level=logging.INFO)

r = redis.Redis(decode_responses=True)

TRADE_JOURNAL_KEY = "trade_journal"   # Redis list

def log_trade(trade: dict):
    trade_id = trade.get("trade_id") or f"T-{uuid.uuid4().hex[:10]}"

    record = {
        "trade_id": trade_id,
        "time": int(time.time()),
        **trade
    }

    r.rpush(TRADE_JOURNAL_KEY, json.dumps(record))
    log.info("📒 TRADE LOGGED | %s", trade_id)

def get_all_trades():
    return [json.loads(x) for x in r.lrange(TRADE_JOURNAL_KEY, 0, -1)]
