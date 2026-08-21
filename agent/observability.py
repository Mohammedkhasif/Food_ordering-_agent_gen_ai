"""Langfuse observability and tracing integration with PII masking."""

import os
import logging
from config import config

logger = logging.getLogger(__name__)


def get_langfuse_handler(
    session_id: str,
    checkout_stage: str = "NONE",
    metadata: dict | None = None,
):
    """Creates a Langfuse CallbackHandler for tracing.

    Returns None if Langfuse credentials are not configured.
    """
    if not config.LANGFUSE_PUBLIC_KEY or not config.LANGFUSE_SECRET_KEY:
        return None

    try:
        # Ensure environment variables are set for Langfuse client
        os.environ["LANGFUSE_PUBLIC_KEY"] = config.LANGFUSE_PUBLIC_KEY
        os.environ["LANGFUSE_SECRET_KEY"] = config.LANGFUSE_SECRET_KEY
        os.environ["LANGFUSE_HOST"] = config.LANGFUSE_HOST
        os.environ["LANGFUSE_BASE_URL"] = config.LANGFUSE_HOST

        from langfuse.langchain import CallbackHandler

        handler = CallbackHandler()
        return handler
    except Exception as e:
        logger.warning("Failed to initialize Langfuse handler: %s", e)
        return None
