"""Configuration module for food-ordering-ai-agent.

Loads environment variables from .env and provides strongly-typed configuration
with fail-fast validation and safe logging (no secrets logged).
"""

import os
import logging
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)


@dataclass(frozen=True)
class AppConfig:
    # Groq LLM
    GROQ_API_KEY: str
    GROQ_MODEL: str = "openai/gpt-oss-120b"

    # Langfuse Observability
    LANGFUSE_PUBLIC_KEY: str | None = None
    LANGFUSE_SECRET_KEY: str | None = None
    LANGFUSE_HOST: str = "https://cloud.langfuse.com"

    # Database
    DATABASE_PATH: str = str(BASE_DIR / "data" / "food_ordering.db")

    # Flask
    FLASK_SECRET_KEY: str = "dev_secret_key_change_in_production"
    FLASK_ENV: str = "development"
    LOG_LEVEL: str = "INFO"

    # Business Rules
    CURRENCY_SYMBOL: str = "₹"
    DEFAULT_PAYMENT_METHOD: str = "CASH_ON_DELIVERY"
    CANCELLABLE_STATUSES: list[str] = field(
        default_factory=lambda: ["PENDING", "CONFIRMED"]
    )


def load_config() -> AppConfig:
    """Loads configuration and performs fail-fast validation."""
    is_testing = bool(os.getenv("TESTING") or "PYTEST_CURRENT_TEST" in os.environ)
    groq_api_key = os.getenv("GROQ_API_KEY", "").strip()

    if not groq_api_key and not is_testing:
        raise ValueError(
            "CRITICAL: GROQ_API_KEY is not set in environment or .env file. "
            "Please copy .env.example to .env and set your GROQ_API_KEY."
        )

    # In test mode, fallback to dummy key if empty
    if not groq_api_key:
        groq_api_key = "dummy_groq_key_for_testing"

    groq_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
    langfuse_public = os.getenv("LANGFUSE_PUBLIC_KEY", "").strip() or None
    langfuse_secret = os.getenv("LANGFUSE_SECRET_KEY", "").strip() or None
    langfuse_host = (
        os.getenv("LANGFUSE_HOST", "").strip()
        or os.getenv("LANGFUSE_BASE_URL", "").strip()
        or "https://cloud.langfuse.com"
    )

    db_path_env = os.getenv("DATABASE_PATH", "data/food_ordering.db").strip()
    if os.path.isabs(db_path_env):
        database_path = db_path_env
    else:
        database_path = str(BASE_DIR / db_path_env)

    flask_secret_key = os.getenv(
        "FLASK_SECRET_KEY", "dev_secret_key_change_in_production"
    ).strip()
    flask_env = os.getenv("FLASK_ENV", "development").strip()
    log_level = os.getenv("LOG_LEVEL", "INFO").strip()
    currency_symbol = os.getenv("CURRENCY_SYMBOL", "₹").strip()
    default_payment_method = os.getenv(
        "DEFAULT_PAYMENT_METHOD", "CASH_ON_DELIVERY"
    ).strip()

    cancellable_raw = os.getenv("CANCELLABLE_STATUSES", "PENDING,CONFIRMED")
    cancellable_statuses = [
        s.strip().upper() for s in cancellable_raw.split(",") if s.strip()
    ]

    return AppConfig(
        GROQ_API_KEY=groq_api_key,
        GROQ_MODEL=groq_model,
        LANGFUSE_PUBLIC_KEY=langfuse_public,
        LANGFUSE_SECRET_KEY=langfuse_secret,
        LANGFUSE_HOST=langfuse_host,
        DATABASE_PATH=database_path,
        FLASK_SECRET_KEY=flask_secret_key,
        FLASK_ENV=flask_env,
        LOG_LEVEL=log_level,
        CURRENCY_SYMBOL=currency_symbol,
        DEFAULT_PAYMENT_METHOD=default_payment_method,
        CANCELLABLE_STATUSES=cancellable_statuses,
    )


# Global singleton instance
config = load_config()


def log_safe_config(logger: logging.Logger) -> None:
    """Logs loaded configuration without revealing secret values."""
    logger.info("=== Food Ordering Agent Configuration ===")
    logger.info("GROQ_API_KEY: %s", "set" if config.GROQ_API_KEY else "not set")
    logger.info("GROQ_MODEL: %s", config.GROQ_MODEL)
    logger.info("LANGFUSE_PUBLIC_KEY: %s", "set" if config.LANGFUSE_PUBLIC_KEY else "not set")
    logger.info("LANGFUSE_SECRET_KEY: %s", "set" if config.LANGFUSE_SECRET_KEY else "not set")
    logger.info("LANGFUSE_HOST: %s", config.LANGFUSE_HOST)
    logger.info("DATABASE_PATH: %s", config.DATABASE_PATH)
    logger.info("FLASK_ENV: %s", config.FLASK_ENV)
    logger.info("LOG_LEVEL: %s", config.LOG_LEVEL)
    logger.info("CURRENCY_SYMBOL: %s", config.CURRENCY_SYMBOL)
    logger.info("DEFAULT_PAYMENT_METHOD: %s", config.DEFAULT_PAYMENT_METHOD)
    logger.info("CANCELLABLE_STATUSES: %s", config.CANCELLABLE_STATUSES)
    logger.info("=========================================")
