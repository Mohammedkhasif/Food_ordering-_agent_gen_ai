"""Cart tools for inspecting and updating the shopping cart."""

from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from tools.schemas import success_envelope, error_envelope
from services import cart_service


def _get_session_and_db(config: RunnableConfig) -> tuple[str, str | None]:
    configurable = config.get("configurable", {}) if config else {}
    session_id = configurable.get("session_id") or configurable.get("thread_id") or "default_session"
    db_path = configurable.get("db_path")
    return session_id, db_path


@tool
def add_to_cart_tool(
    item_id: int, quantity: int = 1, config: RunnableConfig = None
) -> dict:
    """Adds an active menu item with specified quantity to the current session's shopping cart.
    Validates stock, item availability, and computes live subtotals.
    """
    session_id, db_path = _get_session_and_db(config)
    try:
        updated_cart = cart_service.add_to_cart(
            session_id=session_id,
            item_id=item_id,
            quantity=quantity,
            db_path=db_path,
        )
        return success_envelope(updated_cart)
    except LookupError as le:
        return error_envelope("ITEM_NOT_FOUND", str(le))
    except ValueError as ve:
        err_str = str(ve)
        if "Insufficient stock" in err_str:
            return error_envelope("OUT_OF_STOCK", err_str)
        elif "unavailable" in err_str:
            return error_envelope("ITEM_UNAVAILABLE", err_str)
        return error_envelope("INVALID_QUANTITY", err_str)
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))


@tool
def view_cart_tool(config: RunnableConfig = None) -> dict:
    """Retrieves all current items, unit prices, item quantities, and grand total in the cart.
    Always reflects real-time database prices.
    """
    session_id, db_path = _get_session_and_db(config)
    try:
        cart = cart_service.view_cart(session_id=session_id, db_path=db_path)
        return success_envelope(cart)
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))


@tool
def update_cart_tool(
    item_id: int, quantity: int, config: RunnableConfig = None
) -> dict:
    """Updates the total quantity of an item in the cart. If quantity is 0, removes the item."""
    session_id, db_path = _get_session_and_db(config)
    try:
        updated_cart = cart_service.update_cart(
            session_id=session_id,
            item_id=item_id,
            quantity=quantity,
            db_path=db_path,
        )
        return success_envelope(updated_cart)
    except LookupError as le:
        return error_envelope("ITEM_NOT_FOUND", str(le))
    except ValueError as ve:
        err_str = str(ve)
        if "Insufficient stock" in err_str:
            return error_envelope("OUT_OF_STOCK", err_str)
        return error_envelope("INVALID_QUANTITY", err_str)
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))


@tool
def remove_from_cart_tool(
    item_id: int, config: RunnableConfig = None
) -> dict:
    """Removes a specific item completely from the session shopping cart."""
    session_id, db_path = _get_session_and_db(config)
    try:
        updated_cart = cart_service.remove_from_cart(
            session_id=session_id, item_id=item_id, db_path=db_path
        )
        return success_envelope(updated_cart)
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))


@tool
def clear_cart_tool(config: RunnableConfig = None) -> dict:
    """Empties all items from the current session shopping cart."""
    session_id, db_path = _get_session_and_db(config)
    try:
        cleared = cart_service.clear_cart(session_id=session_id, db_path=db_path)
        return success_envelope(cleared)
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))
