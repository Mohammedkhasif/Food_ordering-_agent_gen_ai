"""LLM Model Provider Factory."""

import logging
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_groq import ChatGroq
from config import config
from llm.config import llm_config

logger = logging.getLogger("llm_factory")


def get_chat_model() -> BaseChatModel:
    """Instantiates and returns the configured Chat LLM with timeout and retry settings."""
    provider = llm_config.PRIMARY_PROVIDER.lower()

    if provider == "groq":
        return ChatGroq(
            model=llm_config.PRIMARY_MODEL,
            api_key=config.GROQ_API_KEY,
            temperature=llm_config.TEMPERATURE,
            timeout=llm_config.TIMEOUT_SECONDS,
            max_retries=llm_config.MAX_RETRIES,
        )

    # Default fallback to Groq
    return ChatGroq(
        model=config.GROQ_MODEL,
        api_key=config.GROQ_API_KEY,
        temperature=0.0,
    )
