"""Menu service managing menu queries and registration of requested off-menu items."""

from typing import Any
from database.factory import get_repository


def search_menu(query: str = "", db_path: str | None = None) -> list[dict[str, Any]]:
    """Searches active menu items matching query string."""
    repo = get_repository(db_path=db_path)
    return repo.search_menu(query=query)


def get_menu_item(item_id: int, db_path: str | None = None) -> dict[str, Any] | None:
    """Retrieves authoritative menu item by ID."""
    repo = get_repository(db_path=db_path)
    return repo.get_menu_item(item_id=item_id)


def register_requested_item(
    name: str, category: str | None = None, db_path: str | None = None
) -> dict[str, Any]:
    """Logs an unknown item to requested_items and creates an unavailable pending review row in menu."""
    repo = get_repository(db_path=db_path)
    return repo.register_requested_item(name=name, category=category)
