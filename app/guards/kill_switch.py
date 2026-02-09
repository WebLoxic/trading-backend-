
#kill_switch.py 

class KillSwitch:
    def __init__(self):
        self._active = False

    def enable(self):
        self._active = True

    def disable(self):
        self._active = False

    def is_active(self):
        return self._active


kill_switch = KillSwitch()
