import math
import time
from threading import Lock
from .exceptions import GatewayUnavailable

class RateLimiter:
    def __init__(self, interval=1.0, clock=time.monotonic, sleep=time.sleep):
        self.interval = interval
        self.clock = clock
        self.sleep = sleep
        self.next_request = 0.0
        self.lock = Lock()

    def wait(self, deadline):
        delay = max(0.0, self.next_request - self.clock())
        if delay > max(0.0, deadline - self.clock()):
            raise GatewayUnavailable('Provider cooldown exceeds wait budget')
        if delay:
            self.sleep(delay)
        self.next_request = self.clock() + self.interval

    def cooldown(self, seconds):
        if not math.isfinite(seconds) or seconds < 0:
            seconds = 60.0
        self.next_request = max(self.next_request, self.clock() + seconds)
