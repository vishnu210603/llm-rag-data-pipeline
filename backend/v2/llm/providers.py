import os
from dataclasses import dataclass
from functools import lru_cache
from openai import OpenAI
# Loads the existing environment configuration.
from backend.v2.config import GROQ_MODEL
@dataclass(frozen=True)
class Provider:
    name: str
    model: str
    base_url: str
    api_key: str
    timeout: float = 30
    supports_tools: bool = True
    def client(self):
        return OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=self.timeout,
            max_retries=0
        )
@lru_cache(maxsize=1)
def get_providers():
    providers = {}
    timeout = float(
        os.getenv("LLM_PROVIDER_TIMEOUT", "30")
    )
    groq_key = os.getenv("GROQ_API_KEY")
    if groq_key:
        providers["groq"] = Provider(
            name="groq",
            model=GROQ_MODEL,
            base_url="https://api.groq.com/openai/v1",
            api_key=groq_key,
            timeout=timeout
        )
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        providers["gemini"] = Provider(
            name="gemini",
            model=os.getenv(
                "GEMINI_MODEL",
                "gemini-3.8-flash"
            ),
            base_url=(
                "https://generativelanguage.googleapis.com"
                "/v1beta/openai/"
            ),
            api_key=gemini_key,
            timeout=timeout
        )
    if os.getenv(
        "OLLAMA_ENABLED", "false"
    ).lower() == "true":
        providers["ollama"] = Provider(
            name="ollama",
            model=os.getenv(
                "OLLAMA_MODEL",
                "qwen2.5:3b"
            ),
            base_url=os.getenv(
                "OLLAMA_BASE_URL",
                "http://127.0.0.1:11434/v1"
            ),
            api_key="ollama",
            timeout=90,
            supports_tools=False
        )
    order = os.getenv(
        "LLM_PROVIDER_ORDER",
        "groq,gemini,ollama"
    ).split(",")
    ordered = {}
    for name in order:
        name = name.strip().lower()
        if name in providers:
            ordered[name] = providers[name]
    return ordered
def provider_status():
    return [
        {
            "provider": provider.name,
            "model": provider.model,
            "supports_tools": provider.supports_tools
        }
        for provider in get_providers().values()
    ]
if __name__ == "__main__":
    import json
    print(json.dumps(
        provider_status(),
        indent=2
    ))
