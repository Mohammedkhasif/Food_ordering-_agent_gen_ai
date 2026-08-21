"""LLM provider configuration and timeouts."""

import os
from dataclasses import dataclass
from config import config


@dataclass(frozen=True)
class LLMConfig:
    PRIMARY_PROVIDER: str = "groq"
    PRIMARY_MODEL: str = config.GROQ_MODEL
    FALLBACK_PROVIDER: str | None = None
    FALLBACK_MODEL: str | None = None
    TIMEOUT_SECONDS: float = 30.0
    MAX_RETRIES: int = 2
    TEMPERATURE: float = 0.0


llm_config = LLMConfig(
    PRIMARY_PROVIDER=os.getenv("LLM_PRIMARY_PROVIDER", "groq"),
    PRIMARY_MODEL=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
    FALLBACK_PROVIDER=os.getenv("LLM_FALLBACK_PROVIDER", None),
    FALLBACK_MODEL=os.getenv("LLM_FALLBACK_MODEL", None),
    TIMEOUT_SECONDS=float(os.getenv("LLM_TIMEOUT", "30.0")),
    MAX_RETRIES=int(os.getenv("LLM_MAX_RETRIES", "2")),
    TEMPERATURE=float(os.getenv("LLM_TEMPERATURE", "0.0")),
)
