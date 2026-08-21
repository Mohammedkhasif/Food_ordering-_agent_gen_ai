"""Cart service managing cart items, quantities, and live price/stock validation."""

from typing import Any
from database.factory import get_repository


def get_or_create_cart(session_id: str, db_path: str | None = None) -> int:
    """Gets or creates cart for session."""
    repo = get_repository(db_path=db_path)
    return repo.get_or_create_cart(session_id=session_id)


def view_cart(session_id: str, db_path: str | None = None) -> dict[str, Any]:
    """Calculates and returns current cart state with live prices and totals."""
    repo = get_repository(db_path=db_path)
    return repo.view_cart(session_id=session_id)


def add_to_cart(
    session_id: str, item_id: int, quantity: int = 1, db_path: str | None = None
) -> dict[str, Any]:
    """Adds a menu item to the cart after validating availability and stock."""
    repo = get_repository(db_path=db_path)
    return repo.add_to_cart(session_id=session_id, item_id=item_id, quantity=quantity)


def update_cart(
    session_id: str, item_id: int, quantity: int, db_path: str | None = None
) -> dict[str, Any]:
    """Updates the quantity of an item in the cart. If quantity <= 0, removes it."""
    repo = get_repository(db_path=db_path)
    return repo.update_cart(session_id=session_id, item_id=item_id, quantity=quantity)


def remove_from_cart(
    session_id: str, item_id: int, db_path: str | None = None
) -> dict[str, Any]:
    """Removes an item from the cart."""
    repo = get_repository(db_path=db_path)
    return repo.remove_from_cart(session_id=session_id, item_id=item_id)


def clear_cart(session_id: str, db_path: str | None = None) -> dict[str, Any]:
    """Empties all items from the cart."""
    repo = get_repository(db_path=db_path)
    return repo.clear_cart(session_id=session_id)
