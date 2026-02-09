
#cpu_guard.py 

import time
import psutil

class CPUGuard:
    def __init__(self, max_cpu=75):
        self.max_cpu = max_cpu
        self.last_check = 0

    def allow(self):
        now = time.time()
        if now - self.last_check < 2:
            return True

        self.last_check = now
        cpu = psutil.cpu_percent()
        return cpu < self.max_cpu


cpu_guard = CPUGuard()
