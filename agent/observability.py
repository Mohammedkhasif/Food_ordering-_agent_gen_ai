"""Langfuse observability and tracing integration with PII masking."""

import logging
from config import config

logger = logging.getLogger(__name__)


def get_langfuse_handler(
    session_id: str,
    checkout_stage: str = "NONE",
    metadata: dict | None = None,
):
    """Creates a Langfuse CallbackHandler for tracing with masked PII and metadata.

    Returns None if Langfuse credentials are not configured.
    """
    if not config.LANGFUSE_PUBLIC_KEY or not config.LANGFUSE_SECRET_KEY:
        return None

    try:
        from langfuse.langchain import CallbackHandler

        trace_metadata = {
            "session_id": session_id,
            "environment": config.FLASK_ENV,
            "agent_version": "1.0.0",
        }
        if metadata:
            for k, v in metadata.items():
                if "phone" in k.lower() and isinstance(v, str):
                    # Mask phone numbers
                    trace_metadata[k] = v[:2] + "X" * (len(v) - 4) + v[-2:] if len(v) >= 8 else v
                elif "key" not in k.lower() and "secret" not in k.lower():
                    trace_metadata[k] = v

        handler = CallbackHandler(
            public_key=config.LANGFUSE_PUBLIC_KEY,
            secret_key=config.LANGFUSE_SECRET_KEY,
            host=config.LANGFUSE_HOST,
            session_id=session_id,
            tags=[f"stage:{checkout_stage}", f"env:{config.FLASK_ENV}"],
            metadata=trace_metadata,
        )
        return handler
    except Exception as e:
        logger.warning("Failed to initialize Langfuse handler: %s", e)
        return None
