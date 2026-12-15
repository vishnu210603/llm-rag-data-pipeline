
import os
import time
import secrets
import threading

from collections import defaultdict, deque

from fastapi import Request, HTTPException

# Load environment configuration
from backend.config import ROOT_DIR


API_SECRET = os.getenv("API_SECRET", "")
APP_ENV = os.getenv("APP_ENV", "development")

IS_PRODUCTION = APP_ENV.lower() == "production"

RATE_LIMIT_WINDOW = 60
CHAT_RATE_LIMIT = 10
READ_RATE_LIMIT = 60

request_history = defaultdict(deque)
rate_limit_lock = threading.Lock()


if IS_PRODUCTION and len(API_SECRET) < 32:
    raise RuntimeError(
        "A secure API_SECRET is required in production."
    )


def verify_api_key(request: Request):

    if not API_SECRET:
        if IS_PRODUCTION:
            raise HTTPException(
                status_code=503,
                detail="API authentication unavailable."
            )
        return

    provided_key = request.headers.get("X-API-Key", "")

    if not secrets.compare_digest(
        provided_key.encode("utf-8"),
        API_SECRET.encode("utf-8")
    ):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized API request."
        )


def enforce_rate_limit(request: Request):

    is_chat = (
    request.url.path.rstrip("/") == "/api/v2/chat"
)

    bucket = "chat" if is_chat else "read"

    limit = (
        CHAT_RATE_LIMIT
        if is_chat
        else READ_RATE_LIMIT
    )

    now = time.monotonic()

    with rate_limit_lock:

        history = request_history[bucket]

        while history and now - history[0] >= RATE_LIMIT_WINDOW:
            history.popleft()

        if len(history) >= limit:
            raise HTTPException(
                status_code=429,
                detail="Usage limit reached. Please try again shortly.",
                headers={"Retry-After": "60"}
            )

        history.append(now)


def protect_api(request: Request):

    verify_api_key(request)
    enforce_rate_limit(request)
