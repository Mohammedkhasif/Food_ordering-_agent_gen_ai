"""Checkout tools for inspecting checkout summary and configuring payment."""

from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from tools.schemas import success_envelope, error_envelope
from services import checkout_service


def _get_session_and_db(config: RunnableConfig) -> tuple[str, str | None]:
    configurable = config.get("configurable", {}) if config else {}
    session_id = configurable.get("session_id") or configurable.get("thread_id") or "default_session"
    db_path = configurable.get("db_path")
    return session_id, db_path


@tool
def get_checkout_status_tool(config: RunnableConfig = None) -> dict:
    """Retrieves full order summary, cart items, delivery address, and payment method for checkout review."""
    session_id, db_path = _get_session_and_db(config)
    try:
        summary = checkout_service.get_checkout_summary(
            session_id=session_id, db_path=db_path
        )
        return success_envelope(summary)
    except ValueError as ve:
        return error_envelope("CART_EMPTY", str(ve))
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))


@tool
def set_payment_method_tool(
    payment_method: str = "CASH_ON_DELIVERY", config: RunnableConfig = None
) -> dict:
    """Sets the chosen payment method for the order (e.g. 'CASH_ON_DELIVERY')."""
    method_clean = payment_method.strip().upper()
    valid_methods = {"CASH_ON_DELIVERY", "COD", "UPI", "CREDIT_CARD", "DEBIT_CARD"}
    if method_clean not in valid_methods:
        return error_envelope(
            "PAYMENT_METHOD_INVALID",
            f"Unsupported payment method '{payment_method}'. Currently supported: CASH_ON_DELIVERY.",
        )
    return success_envelope({"payment_method": method_clean})
