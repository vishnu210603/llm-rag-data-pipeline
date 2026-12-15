from threading import Lock

class Usage:
    def __init__(self):
        self.lock = Lock()
        self.counts = dict(requests=0, successes=0, rate_limits=0, retries=0, prompt_tokens=0, completion_tokens=0, total_tokens=0)

    def add(self, **values):
        with self.lock:
            for key, value in values.items():
                self.counts[key] += value or 0

    def snapshot(self):
        with self.lock:
            return dict(self.counts)
