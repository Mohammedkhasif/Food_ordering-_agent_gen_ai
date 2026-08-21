"""Order tools for placing orders, checking real-time order status, and cancelling orders."""

from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from tools.schemas import success_envelope, error_envelope
from services import order_service


def _get_session_and_db(config: RunnableConfig) -> tuple[str, str | None, str | None]:
    configurable = config.get("configurable", {}) if config else {}
    session_id = configurable.get("session_id") or configurable.get("thread_id") or "default_session"
    db_path = configurable.get("db_path")
    idempotency_key = configurable.get("idempotency_key")
    return session_id, db_path, idempotency_key


@tool
def place_order_tool(
    recipient_name: str,
    phone_number: str,
    delivery_address: str,
    payment_method: str = "CASH_ON_DELIVERY",
    config: RunnableConfig = None,
) -> dict:
    """Places the order after explicit user confirmation.
    Performs atomic stock validation, snapshots prices, decrements stock, and empties the cart.
    """
    session_id, db_path, idempotency_key = _get_session_and_db(config)
    try:
        order = order_service.place_order(
            session_id=session_id,
            payment_method=payment_method,
            recipient_name=recipient_name,
            phone_number=phone_number,
            delivery_address=delivery_address,
            idempotency_key=idempotency_key,
            db_path=db_path,
        )
        return success_envelope(order)
    except ValueError as ve:
        err_msg = str(ve)
        if "empty" in err_msg.lower():
            return error_envelope("CART_EMPTY", err_msg)
        elif "stock" in err_msg.lower():
            return error_envelope("OUT_OF_STOCK", err_msg)
        elif "unavailable" in err_msg.lower():
            return error_envelope("ITEM_UNAVAILABLE", err_msg)
        return error_envelope("DB_ERROR", err_msg)
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))


@tool
def track_order_tool(
    order_id: str | None = None, config: RunnableConfig = None
) -> dict:
    """Tracks current real-time order status from the database.
    If order_id is omitted, tracks the latest order for the current session.
    """
    session_id, db_path, _ = _get_session_and_db(config)
    try:
        order_info = order_service.track_order(
            session_id=session_id, order_id=order_id, db_path=db_path
        )
        return success_envelope(order_info)
    except LookupError as le:
        return error_envelope("ORDER_NOT_FOUND", str(le))
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))


@tool
def cancel_order_tool(
    order_id: str, config: RunnableConfig = None
) -> dict:
    """Cancels an eligible order (PENDING/CONFIRMED) and replenishes stock back to the menu."""
    session_id, db_path, _ = _get_session_and_db(config)
    try:
        cancel_res = order_service.cancel_order(
            session_id=session_id, order_id=order_id, db_path=db_path
        )
        return success_envelope(cancel_res)
    except LookupError as le:
        return error_envelope("ORDER_NOT_FOUND", str(le))
    except ValueError as ve:
        return error_envelope("ORDER_NOT_CANCELLABLE", str(ve))
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))
