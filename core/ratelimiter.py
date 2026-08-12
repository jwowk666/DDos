"""Token Bucket — يضبط المعدل المحلي للإرسال"""
import threading
import time

class TokenBucket:
    def __init__(self, rate, capacity):
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last = time.monotonic()
        self.lock = threading.Lock()

    def acquire(self, n=1, timeout=None):
        with self.lock:
            now = time.monotonic()
            self.tokens = min(self.capacity,
                              self.tokens + (now - self.last) * self.rate)
            self.last = now
            if self.tokens >= n:
                self.tokens -= n
                return True
            if timeout is not None:
                wait = (n - self.tokens) / self.rate
                if wait <= timeout:
                    time.sleep(wait)
                    self.tokens = 0
                    return True
            return False
