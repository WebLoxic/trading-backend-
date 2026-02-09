
#ml_indicator_bridge.py 

import time
import json
import logging
import redis

log = logging.getLogger("ml_indicator_bridge")
logging.basicConfig(level=logging.INFO)

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

def ai_ml_stream_key(token, tf):
    return f"ai_ml_stream:{token}:{tf}"

def indicator_pub_key(token, tf, name):
    return f"indicator:{token}:{tf}:{name}"

def indicator_last_key(token, tf, name):
    return f"indicator:last:{token}:{tf}:{name}"

def run_ml_indicator_bridge():
    log.info("🧠 ML → INDICATOR BRIDGE STARTED")

    stream_pos = {}

    while True:
        try:
            streams = {}

            for key in r.scan_iter("ai_ml_stream:*:*"):
                streams[key] = stream_pos.get(key, "0")

            if not streams:
                time.sleep(0.5)
                continue

            data = r.xread(streams, block=1000, count=20)

            for stream, entries in data:
                _, token, tf = stream.split(":")
                token = int(token)

                for msg_id, row in entries:
                    stream_pos[stream] = msg_id

                    payload = {
                        "time": int(row["time"]),
                        "up_prob": float(row["up_prob"]),
                        "down_prob": float(row["down_prob"]),
                        "direction": row["direction"],
                    }

                    json_payload = json.dumps(payload)

                    r.set(
                        indicator_last_key(token, tf, "ml_trend"),
                        json_payload
                    )

                    r.publish(
                        indicator_pub_key(token, tf, "ml_trend"),
                        json_payload
                    )

                    log.info(
                        "🤖 ML_TREND | %s | %s | %s",
                        token, tf, payload["direction"]
                    )

        except Exception:
            log.exception("🔥 ML INDICATOR BRIDGE ERROR")
            time.sleep(1)

if __name__ == "__main__":
    run_ml_indicator_bridge()
