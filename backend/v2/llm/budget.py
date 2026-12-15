
import os
import threading

from datetime import datetime, timezone


class LLMBudgetExceeded(RuntimeError):
    """Daily intelligence usage budget exhausted."""


class LLMBudget:

    def __init__(self):

        self.daily_limit = int(
            os.getenv(
                "LLM_DAILY_REQUEST_LIMIT",
                "300"
            )
        )

        if self.daily_limit < 1:
            raise ValueError(
                "LLM daily limit must be positive"
            )

        self.lock = threading.Lock()

        self.current_day = self.today()

        self.requests = 0

    @staticmethod
    def today():

        return datetime.now(
            timezone.utc
        ).date()

    def reset_if_required(self):

        today = self.today()

        if today != self.current_day:

            self.current_day = today

            self.requests = 0

    def consume(self):

        with self.lock:

            self.reset_if_required()

            if self.requests >= self.daily_limit:

                raise LLMBudgetExceeded(
                    "Daily AI usage limit reached"
                )

            self.requests += 1

    def snapshot(self):

        with self.lock:

            self.reset_if_required()

            return {
                "date": self.current_day.isoformat(),
                "used": self.requests,
                "limit": self.daily_limit,
                "remaining": max(
                    0,
                    self.daily_limit - self.requests
                )
            }


llm_budget = LLMBudget()


def enforce_llm_budget(request):

    if (
        request.method.upper() == "POST"
        and request.url.path.rstrip("/").endswith(
            "/chat/completions"
        )
    ):

        llm_budget.consume()
