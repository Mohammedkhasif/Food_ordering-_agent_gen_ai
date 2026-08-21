"""Abstract base repository interface for Food Ordering Agent.

Defines the contract for Menu, Cart, Address, Order, and Audit operations,
enabling seamless switching between SQLite (local/testing) and PostgreSQL (production).
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseRepository(ABC):
    """Abstract repository interface for database operations."""

    # ----------------------------------------------------
    # MENU OPERATIONS
    # ----------------------------------------------------
    @abstractmethod
    def search_menu(self, query: str = "") -> list[dict[str, Any]]:
        """Searches active menu items matching query string."""
        pass

    @abstractmethod
    def get_menu_item(self, item_id: int) -> dict[str, Any] | None:
        """Retrieves single menu item by ID."""
        pass

    @abstractmethod
    def register_requested_item(
        self, name: str, category: str | None = None
    ) -> dict[str, Any]:
        """Logs unknown item demand and updates requested_items table."""
        pass

    # ----------------------------------------------------
    # CART OPERATIONS
    # ----------------------------------------------------
    @abstractmethod
    def get_or_create_cart(self, session_id: str) -> int:
        """Retrieves or creates cart for given session."""
        pass

    @abstractmethod
    def view_cart(self, session_id: str) -> dict[str, Any]:
        """Calculates and returns live cart state and computed totals."""
        pass

    @abstractmethod
    def add_to_cart(
        self, session_id: str, item_id: int, quantity: int = 1
    ) -> dict[str, Any]:
        """Adds menu item to cart with stock validation."""
        pass

    @abstractmethod
    def update_cart(
        self, session_id: str, item_id: int, quantity: int
    ) -> dict[str, Any]:
        """Updates item quantity in cart."""
        pass

    @abstractmethod
    def remove_from_cart(self, session_id: str, item_id: int) -> dict[str, Any]:
        """Removes single item from cart."""
        pass

    @abstractmethod
    def clear_cart(self, session_id: str) -> dict[str, Any]:
        """Empties all items from cart."""
        pass

    # ----------------------------------------------------
    # ADDRESS OPERATIONS
    # ----------------------------------------------------
    @abstractmethod
    def save_address(
        self,
        session_id: str,
        recipient_name: str,
        phone_number: str,
        address_line: str,
        city: str,
        state: str,
        pincode: str,
        label: str | None = "Home",
        is_default: bool = False,
    ) -> dict[str, Any]:
        """Validates and saves a delivery address."""
        pass

    @abstractmethod
    def list_saved_addresses(self, session_id: str) -> list[dict[str, Any]]:
        """Lists all saved delivery addresses for a session."""
        pass

    @abstractmethod
    def get_default_address(self, session_id: str) -> dict[str, Any] | None:
        """Retrieves default address for session."""
        pass

    @abstractmethod
    def set_default_address(
        self, session_id: str, address_id: int
    ) -> dict[str, Any]:
        """Sets a saved address as the session default."""
        pass

    # ----------------------------------------------------
    # ORDER & AUDIT OPERATIONS
    # ----------------------------------------------------
    @abstractmethod
    def place_order(
        self,
        session_id: str,
        payment_method: str,
        recipient_name: str,
        phone_number: str,
        delivery_address: str,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Atomically places an order with idempotency protection and stock decrement."""
        pass

    @abstractmethod
    def track_order(
        self, session_id: str, order_id: str | None = None
    ) -> dict[str, Any]:
        """Tracks live status of an order."""
        pass

    @abstractmethod
    def cancel_order(
        self,
        session_id: str,
        order_id: str,
        cancellable_statuses: list[str] | None = None,
    ) -> dict[str, Any]:
        """Cancels an order and restores inventory."""
        pass

    @abstractmethod
    def get_order_status_history(
        self, order_id: str
    ) -> list[dict[str, Any]]:
        """Retrieves audit status transition history for an order."""
        pass
