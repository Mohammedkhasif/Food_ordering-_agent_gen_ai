"""Menu tools for querying active dishes and registering off-menu items."""

from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from tools.schemas import success_envelope, error_envelope
from services import menu_service


@tool
def search_menu_tool(query: str = "", config: RunnableConfig = None) -> dict:
    """Searches the restaurant menu for available dishes matching a name or category query.
    Returns item names, categories, descriptions, live prices, and stock.
    Never returns unavailable or unreviewed items.
    """
    try:
        db_path = config.get("configurable", {}).get("db_path") if config else None
        results = menu_service.search_menu(query=query, db_path=db_path)
        return success_envelope(results)
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))


@tool
def get_menu_item_tool(item_id: int, config: RunnableConfig = None) -> dict:
    """Retrieves authoritative details for a specific menu item by its integer ID."""
    try:
        db_path = config.get("configurable", {}).get("db_path") if config else None
        item = menu_service.get_menu_item(item_id=item_id, db_path=db_path)
        if not item:
            return error_envelope("ITEM_NOT_FOUND", f"Menu item with ID {item_id} not found.")
        return success_envelope(item)
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))


@tool
def register_requested_item_tool(
    name: str, category: str | None = None, config: RunnableConfig = None
) -> dict:
    """Logs an unavailable or off-menu item requested by the user into the database for admin review.
    Increments demand counter. Never adds the item to the cart or invents a price/stock.
    """
    try:
        db_path = config.get("configurable", {}).get("db_path") if config else None
        result = menu_service.register_requested_item(
            name=name, category=category, db_path=db_path
        )
        return success_envelope(result)
    except ValueError as ve:
        return error_envelope("ITEM_UNAVAILABLE", str(ve))
    except Exception as e:
        return error_envelope("DB_ERROR", str(e))
