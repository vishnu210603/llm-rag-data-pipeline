
import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

ROOT_DIR = Path(__file__).resolve().parent.parent

load_dotenv(ROOT_DIR / "ai" / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = "openai/gpt-oss-20b"

SNOWFLAKE_CONFIG = {
    "account": os.getenv("SNOWFLAKE_ACCOUNT"),
    "user": os.getenv("SNOWFLAKE_USER"),
    "password": os.getenv("SNOWFLAKE_PASSWORD"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE"),
    "database": os.getenv("SNOWFLAKE_DATABASE", "ZOMATO"),
    "schema": "MARTS",
    "role": os.getenv(
        "SNOWFLAKE_READ_ROLE",
        "ZOMATO_READ_ROLE"
    ),
    "login_timeout": 30,
    "session_parameters": {
        "STATEMENT_TIMEOUT_IN_SECONDS": 60
    }
}

ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:3000,http://localhost:3001"
).split(",")

#EMBEDDING_MODEL = "all-MiniLM-L6-v2"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

RAG_SAMPLE_SIZE = 500
RAG_TOP_K = 8


def get_llm_client():
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is missing")

    return OpenAI(
        api_key=GROQ_API_KEY,
        base_url="https://api.groq.com/openai/v1",
        timeout=60
    )
