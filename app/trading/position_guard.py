

#position_guard.py


class PositionGuard:
    def __init__(self):
        self.open_positions = {}  # token -> side

    def can_buy(self, token):
        return token not in self.open_positions

    def can_sell(self, token):
        return self.open_positions.get(token) == "BUY"

    def on_buy(self, token):
        self.open_positions[token] = "BUY"

    def on_sell(self, token):
        self.open_positions.pop(token, None)


position_guard = PositionGuard()
