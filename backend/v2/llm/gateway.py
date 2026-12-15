from .rate_limiter import RateLimiter
from .usage import Usage
from .exceptions import GatewayUnavailable

class LLMGateway:
    def __init__(self, client_factory, rate_limit_error, limiter=None, attempts=3, wait_budget=30):
        self.client_factory = client_factory
        self.rate_limit_error = rate_limit_error
        self.limiter = limiter or RateLimiter()
        self.attempts = attempts
        self.wait_budget = wait_budget
        self.usage = Usage()

    def create(self, **kwargs):
        deadline = self.limiter.clock() + self.wait_budget
        if not self.limiter.lock.acquire(timeout=self.wait_budget):
            raise GatewayUnavailable('Gateway busy')
        try:
            for attempt in range(self.attempts):
                self.limiter.wait(deadline)
                if attempt:
                    self.usage.add(retries=1)
                self.usage.add(requests=1)
                try:
                    response = self.client_factory().chat.completions.create(**kwargs)
                except self.rate_limit_error as exc:
                    self.usage.add(rate_limits=1)
                    headers = getattr(getattr(exc, 'response', None), 'headers', {})
                    try:
                        delay = max(1.0, float(headers.get('retry-after')))
                    except (TypeError, ValueError):
                        delay = 5 * 2 ** attempt
                    self.limiter.cooldown(delay)
                    if attempt + 1 == self.attempts:
                        raise
                    continue
                usage = getattr(response, 'usage', None)
                self.usage.add(successes=1, **{key: getattr(usage, key, 0) for key in ('prompt_tokens', 'completion_tokens', 'total_tokens')})
                return response
        finally:
            self.limiter.lock.release()

def _client():
    from backend.v2.config import get_llm_client
    return get_llm_client().with_options(max_retries=0, timeout=45)

def build_gateway():
    from openai import RateLimitError
    return LLMGateway(_client, RateLimitError)

# Lazy singleton, initialized under lock.
from threading import Lock
_init_lock = Lock()
_gateway = None

def get_gateway():
    global _gateway
    with _init_lock:
        if _gateway is None:
            _gateway = build_gateway()
        return _gateway
