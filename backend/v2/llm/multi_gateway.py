import os
import time
from threading import Lock
from openai import RateLimitError
from backend.v2.llm.gateway import LLMGateway
from backend.v2.llm.rate_limiter import RateLimiter
from backend.v2.llm.exceptions import GatewayUnavailable
from backend.v2.llm.providers import get_providers
from backend.v2.llm.usage import Usage
RECOVERABLE_ERRORS = {
    "RateLimitError",
    "GatewayUnavailable",
    "APIConnectionError",
    "APITimeoutError",
    "InternalServerError",
    "AuthenticationError",
    "PermissionDeniedError",
    "NotFoundError"
}
class MultiProviderGateway:
    def __init__(self, providers=None, gateways=None):
        self.providers = (
            get_providers()
            if providers is None
            else providers
        )
        self.gateways = {}
        self.usage = Usage()
        self.lock = Lock()
        self.cooldowns = {}
        self.cooldown_seconds = float(
            os.getenv(
                "LLM_PROVIDER_COOLDOWN",
                "60"
            )
        )
        self.attempts = 1
        self.wait_budget = 30
        self.stats = {}
        for name, provider in self.providers.items():
            self.stats[name] = {
                "requests": 0,
                "successes": 0,
                "failures": 0,
                "last_error": None
            }
            if gateways is not None:
                self.gateways[name] = gateways[name]
            else:
                self.gateways[name] = LLMGateway(
                    client_factory=provider.client,
                    rate_limit_error=RateLimitError,
                    limiter=RateLimiter(interval=1.0),
                    attempts=1,
                    wait_budget=5
                )
    def available(self, name):
        with self.lock:
            return (
                time.monotonic()
                >= self.cooldowns.get(name, 0)
            )
    def mark_failure(self, name, error):
        delay = self.cooldown_seconds
        response = getattr(error, "response", None)
        headers = getattr(
            response, "headers", {}
        ) or {}
        try:
            delay = max(
                delay,
                float(headers.get("retry-after", 0))
            )
        except (ValueError, TypeError):
            pass
        with self.lock:
            self.cooldowns[name] = (
                time.monotonic() + delay
            )
            self.stats[name]["failures"] += 1
            self.stats[name]["last_error"] = (
                type(error).__name__
            )
    def create(self, **kwargs):
        errors = []
        requires_tools = bool(kwargs.get("tools"))
        # Do not migrate an existing tool-call transcript
        # between providers. Their tool metadata may differ.
        has_tool_history = any(
            message.get("role") == "tool"
            or message.get("tool_calls")
            for message in kwargs.get("messages", [])
            if isinstance(message, dict)
        )
        preferred = kwargs.pop(
            "preferred_provider", None
        )
        names = list(self.providers)
        if preferred in names:
            names.remove(preferred)
            names.insert(0, preferred)
        if has_tool_history:
            # Existing tool transcripts stay with the
            # original provider when explicitly pinned.
            if preferred is None:
                names = names[:1]
            else:
                names = [preferred]
        for name in names:
            provider = self.providers[name]
            if requires_tools and not provider.supports_tools:
                continue
            if not self.available(name):
                errors.append(
                    f"{name}: cooldown"
                )
                continue
            arguments = dict(kwargs)
            arguments["model"] = provider.model
            with self.lock:
                self.stats[name]["requests"] += 1
            self.usage.add(requests=1)
            try:
                response = self.gateways[name].create(
                    **arguments
                )
            except Exception as error:
                error_type = type(error).__name__
                if error_type not in RECOVERABLE_ERRORS:
                    raise
                self.mark_failure(name, error)
                if error_type == "RateLimitError":
                    self.usage.add(rate_limits=1)
                errors.append(
                    f"{name}: {error_type}"
                )
                continue
            response_usage = getattr(
                response, "usage", None
            )
            self.usage.add(
                successes=1,
                prompt_tokens=getattr(
                    response_usage, "prompt_tokens", 0
                ),
                completion_tokens=getattr(
                    response_usage, "completion_tokens", 0
                ),
                total_tokens=getattr(
                    response_usage, "total_tokens", 0
                )
            )
            with self.lock:
                self.stats[name]["successes"] += 1
            return response
        raise GatewayUnavailable(
            "No compatible provider available: "
            + "; ".join(errors)
        )
    def status(self):
        with self.lock:
            return {
                name: {
                    **self.stats[name],
                    "model": provider.model,
                    "cooldown_remaining": round(
                        max(
                            0,
                            self.cooldowns.get(name, 0)
                            - time.monotonic()
                        ),
                        2
                    )
                }
                for name, provider
                in self.providers.items()
            }
_instance = None
_instance_lock = Lock()
def get_multi_gateway():
    global _instance
    with _instance_lock:
        if _instance is None:
            _instance = MultiProviderGateway()
        return _instance
