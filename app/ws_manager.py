
# app/ws_manager.py

from collections import defaultdict
from fastapi import WebSocket

class WSManager:
    def __init__(self):
        self.clients = defaultdict(set)

    async def broadcast_to_token(self, token: int, data: dict):
        if token not in self.clients:
            return

        dead = set()
        for ws in self.clients[token]:
            try:
                await ws.send_json(data)
            except:
                dead.add(ws)

        for ws in dead:
            self.clients[token].discard(ws)

ws_manager = WSManager()
