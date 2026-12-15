
import os
from pathlib import Path
from functools import lru_cache

from dotenv import load_dotenv
from openai import OpenAI


ROOT_DIR = Path(__file__).resolve().parents[2]

load_dotenv(
    ROOT_DIR / "ai" / ".env",
    interpolate=False
)


APP_ENV = os.getenv(
    "APP_ENV",
    "development"
).lower()

IS_PRODUCTION = APP_ENV == "production"


DATA_DIR = Path(
    os.getenv(
        "DATA_DIR",
        str(ROOT_DIR / "data_v2")
    )
)

DATA_DIR.mkdir(
    parents=True,
    exist_ok=True
)


DUCKDB_PATH = Path(
    os.getenv(
        "DUCKDB_PATH",
        str(DATA_DIR / "analytics.duckdb")
    )
)


DEFAULT_DATABASE = os.getenv(
    "DEFAULT_DATABASE",
    "duckdb"
).lower()


GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
)


EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/all-MiniLM-L6-v2"
)


MAX_QUERY_ROWS = 1000
QUERY_TIMEOUT = 60
MAX_AGENT_STEPS = 5


WEATHER_API_URL = (
    "https://api.open-meteo.com/v1/forecast"
)

GEOCODING_API_URL = (
    "https://geocoding-api.open-meteo.com/v1/search"
)


@lru_cache(maxsize=1)
def get_llm_client():

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError(
            "Groq API configuration unavailable"
        )

    import httpx
    from backend.llm_budget import enforce_llm_budget
    return OpenAI(
        http_client=httpx.Client(
            timeout=45,
            event_hooks={
                "request": [enforce_llm_budget]
            }
        ),
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1",
        timeout=45,
        max_retries=0
    )
