
import os
from pathlib import Path
from functools import lru_cache

from dotenv import load_dotenv
from openai import OpenAI
from cryptography.hazmat.primitives import serialization


ROOT_DIR = Path(__file__).resolve().parent.parent

load_dotenv(
    ROOT_DIR / "ai" / ".env",
    interpolate=False
)


# -----------------------------------
# Environment Configuration
# -----------------------------------

APP_ENV = os.getenv(
    "APP_ENV", "development"
).lower()

IS_PRODUCTION = APP_ENV == "production"


# -----------------------------------
# Groq Configuration
# -----------------------------------

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

GROQ_MODEL = "openai/gpt-oss-20b"


def get_llm_client():

    if not GROQ_API_KEY:
        raise RuntimeError(
            "Groq API configuration unavailable"
        )

    return OpenAI(
        api_key=GROQ_API_KEY,
        base_url="https://api.groq.com/openai/v1",
        timeout=60,
        max_retries=0
    )


# -----------------------------------
# Lazy RSA Private Key Configuration
# -----------------------------------

@lru_cache(maxsize=1)
def load_private_key():

    key_path_value = os.getenv(
        "SNOWFLAKE_PRIVATE_KEY_PATH"
    )

    passphrase = os.getenv(
        "SNOWFLAKE_PRIVATE_KEY_PASSPHRASE"
    )

    if not key_path_value or not passphrase:
        raise RuntimeError(
            "Snowflake credentials unavailable"
        )

    key_path = Path(key_path_value)

    if not key_path.is_absolute():
        key_path = ROOT_DIR / key_path

    private_key = serialization.load_pem_private_key(
        key_path.read_bytes(),
        password=passphrase.encode("utf-8")
    )

    return private_key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )


# -----------------------------------
# Lazy Snowflake Configuration
# -----------------------------------

def get_snowflake_config():

    account = os.getenv("SNOWFLAKE_ACCOUNT")

    if not account:
        raise RuntimeError(
            "Snowflake account is not configured"
        )

    return {
        "account": account,

        "user": os.getenv(
            "SNOWFLAKE_API_USER",
            "ZOMATO_API_USER"
        ),

        "role": os.getenv(
            "SNOWFLAKE_API_ROLE",
            "ZOMATO_API_ROLE"
        ),

        "warehouse": os.getenv(
            "SNOWFLAKE_WAREHOUSE",
            "ZOMATO_WH"
        ),

        "database": "ZOMATO",
        "schema": "MARTS",

        "authenticator": "SNOWFLAKE_JWT",

        "private_key": load_private_key(),

        "login_timeout": 30,

        "enable_server_session_keep_alive_auto_detection": False,

        "session_parameters": {
            "STATEMENT_TIMEOUT_IN_SECONDS": 60
        }
    }


# -----------------------------------
# CORS Configuration
# -----------------------------------

ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://localhost:3001"
    ).split(",")
    if origin.strip()
]


# -----------------------------------
# RAG Configuration
# -----------------------------------

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

RAG_SAMPLE_SIZE = 500

RAG_TOP_K = 8
