# app/db/redis_client.py

import os
import redis

redis_client = redis.Redis(
    host=os.getenv("REDIS_HOST"),
    port=int(os.getenv("REDIS_PORT", 6379)),
    password=os.getenv("REDIS_PASSWORD"),
    ssl=os.getenv("REDIS_TLS", "false").lower() == "true",
    ssl_cert_reqs=None,
    decode_responses=True
)
