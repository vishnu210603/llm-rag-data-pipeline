import unittest
from types import SimpleNamespace as NS
from .gateway import LLMGateway
from .rate_limiter import RateLimiter
from .exceptions import GatewayUnavailable

class Limited(Exception):
    def __init__(self, delay):
        self.response = NS(headers={'retry-after': str(delay)})

class GatewayTests(unittest.TestCase):
    def setup_gateway(self, outcomes):
        self.now = 0
        self.calls = 0
        def sleep(n): self.now += n
        def create(**kwargs):
            self.calls += 1
            item = outcomes.pop(0)
            if isinstance(item, Exception): raise item
            return item
        client = NS(chat=NS(completions=NS(create=create)))
        return LLMGateway(lambda: client, Limited, RateLimiter(clock=lambda:self.now, sleep=sleep))

    def test_success_and_pacing(self):
        response = NS(usage=NS(prompt_tokens=3, completion_tokens=2,total_tokens=5))
        g = self.setup_gateway([response,response])
        g.create(); g.create()
        self.assertEqual(self.now,1)
        self.assertEqual(g.usage.snapshot()['total_tokens'],10)

    def test_retry(self):
        g = self.setup_gateway([Limited(4),NS()])
        g.create()
        self.assertEqual(self.now,4)
        self.assertEqual(g.usage.snapshot()['retries'],1)

    def test_circuit(self):
        g = self.setup_gateway([Limited(120)])
        for _ in range(2):
            with self.assertRaises(GatewayUnavailable): g.create()
        self.assertEqual(self.calls,1)

    def test_other_error(self):
        g = self.setup_gateway([ValueError('bad request')])
        with self.assertRaises(ValueError): g.create()
        self.assertEqual(self.calls,1)
