"""Pydantic input schemas and standard response envelope helpers for LangChain tools."""

from typing import Any
from pydantic import BaseModel, Field


class ToolEnvelope(BaseModel):
    """Standardized response envelope for all tools."""
    success: bool
    data: Any = None
    error: dict[str, str] | None = None


def success_envelope(data: Any) -> dict:
    """Creates a standardized success envelope."""
    return {
        "success": True,
        "data": data,
        "error": None,
    }


def error_envelope(code: str, message: str) -> dict:
    """Creates a standardized error envelope."""
    return {
        "success": False,
        "data": None,
        "error": {
            "code": code,
            "message": message,
        },
    }


# =======================================================
# MENU TOOL SCHEMAS
# =======================================================

class SearchMenuInput(BaseModel):
    """Input for searching the food menu."""
    query: str = Field(
        default="",
        description="The name or category of food/beverage to search for (e.g. 'biryani', 'coke', 'burger').",
    )


class GetMenuItemInput(BaseModel):
    """Input for getting specific menu item details."""
    item_id: int = Field(
        ...,
        description="The integer ID of the menu item to look up.",
    )


class RegisterRequestedItemInput(BaseModel):
    """Input for logging unavailable or off-menu food requests."""
    name: str = Field(
        ...,
        description="The name of the requested item not currently available on the menu.",
    )
    category: str | None = Field(
        default=None,
        description="Optional category of the requested item (e.g. 'Desserts', 'Wraps').",
    )


# =======================================================
# CART TOOL SCHEMAS
# =======================================================

class AddToCartInput(BaseModel):
    """Input for adding an item to the shopping cart."""
    item_id: int = Field(
        ...,
        description="The integer ID of the menu item to add to the cart.",
    )
    quantity: int = Field(
        default=1,
        description="The quantity to add (must be a positive integer).",
    )


class UpdateCartInput(BaseModel):
    """Input for updating item quantity in the shopping cart."""
    item_id: int = Field(
        ...,
        description="The integer ID of the menu item in the cart to update.",
    )
    quantity: int = Field(
        ...,
        description="The new total quantity for this item (0 or negative will remove the item).",
    )


class RemoveFromCartInput(BaseModel):
    """Input for removing an item from the shopping cart."""
    item_id: int = Field(
        ...,
        description="The integer ID of the menu item to remove from the cart.",
    )


class ViewCartInput(BaseModel):
    """Input for viewing the current contents of the shopping cart."""
    pass


class ClearCartInput(BaseModel):
    """Input for clearing all items from the shopping cart."""
    pass


# =======================================================
# ADDRESS TOOL SCHEMAS
# =======================================================

class SaveAddressInput(BaseModel):
    """Input for saving a delivery address."""
    recipient_name: str = Field(..., description="Full name of the person receiving the order.")
    phone_number: str = Field(..., description="10-15 digit contact phone number for delivery.")
    address_line: str = Field(..., description="Street address, house/flat number, landmark.")
    city: str = Field(..., description="City name.")
    state: str = Field(..., description="State name.")
    pincode: str = Field(..., description="Postal PIN code.")
    label: str | None = Field(default="Home", description="Address label e.g. 'Home', 'Office'.")
    is_default: bool = Field(default=False, description="Whether to make this the default address.")


class SetDefaultAddressInput(BaseModel):
    """Input for setting a saved address as the default delivery address."""
    address_id: int = Field(..., description="The ID of the saved address to set as default.")


class ListSavedAddressesInput(BaseModel):
    """Input for listing all saved addresses."""
    pass


class GetDefaultAddressInput(BaseModel):
    """Input for retrieving the current default delivery address."""
    pass


# =======================================================
# CHECKOUT & ORDER TOOL SCHEMAS
# =======================================================

class GetCheckoutStatusInput(BaseModel):
    """Input for retrieving current checkout summary, cart contents, and ready status."""
    pass


class SetPaymentMethodInput(BaseModel):
    """Input for selecting a payment method."""
    payment_method: str = Field(
        default="CASH_ON_DELIVERY",
        description="Selected payment method, e.g. 'CASH_ON_DELIVERY'.",
    )


class PlaceOrderInput(BaseModel):
    """Input for placing the final order."""
    payment_method: str = Field(
        default="CASH_ON_DELIVERY",
        description="The confirmed payment method.",
    )
    recipient_name: str = Field(
        ...,
        description="The recipient's full name.",
    )
    phone_number: str = Field(
        ...,
        description="The contact phone number for the order.",
    )
    delivery_address: str = Field(
        ...,
        description="The full delivery address text.",
    )


class TrackOrderInput(BaseModel):
    """Input for tracking an order."""
    order_id: str | None = Field(
        default=None,
        description="Optional specific order ID (e.g. 'ORD-20260821-AB12'). If omitted, tracks the latest order.",
    )


class CancelOrderInput(BaseModel):
    """Input for cancelling an existing order."""
    order_id: str = Field(
        ...,
        description="The ID of the order to cancel (e.g. 'ORD-20260821-AB12').",
    )
