"""Checkout service for validating checkout readiness and generating order summaries."""

from config import config
from services.cart_service import view_cart
from services.address_service import get_address_by_id, get_default_address


def mask_phone_number(phone: str) -> str:
    """Masks phone number for privacy display (e.g. '9876543210' -> '98XXXXXX10')."""
    if len(phone) >= 8:
        return phone[:2] + "X" * (len(phone) - 4) + phone[-2:]
    return phone


def validate_checkout_prerequisites(
    session_id: str, db_path: str | None = None
) -> dict:
    """Ensures cart is not empty and all items are currently available and in stock."""
    cart = view_cart(session_id, db_path=db_path)
    if cart["is_empty"] or not cart["items"]:
        raise ValueError("Cart is empty. Please add items to your cart before proceeding to checkout.")

    for item in cart["items"]:
        if not item["available"]:
            raise ValueError(
                f"'{item['name']}' in your cart is no longer available. Please remove it before checkout."
            )
        if item["quantity"] > item["stock"]:
            raise ValueError(
                f"Insufficient stock for '{item['name']}'. "
                f"Available: {item['stock']}, in cart: {item['quantity']}."
            )

    return cart


def get_checkout_summary(
    session_id: str,
    address_id: int | None = None,
    payment_method: str | None = None,
    db_path: str | None = None,
) -> dict:
    """Compiles a complete review summary of the order before final confirmation."""
    cart = validate_checkout_prerequisites(session_id, db_path=db_path)

    # Address
    address = None
    if address_id is not None:
        address = get_address_by_id(session_id, address_id, db_path=db_path)
    if not address:
        address = get_default_address(session_id, db_path=db_path)

    chosen_payment = payment_method or config.DEFAULT_PAYMENT_METHOD

    masked_phone = mask_phone_number(address["phone_number"]) if address else None

    items_summary = [
        f"{item['name']} × {item['quantity']} ({config.CURRENCY_SYMBOL}{item['subtotal']:.2f})"
        for item in cart["items"]
    ]

    return {
        "items": cart["items"],
        "items_summary_text": ", ".join(items_summary),
        "total_amount": cart["total_amount"],
        "currency_symbol": config.CURRENCY_SYMBOL,
        "payment_method": chosen_payment,
        "address": address,
        "recipient_name": address["recipient_name"] if address else None,
        "masked_phone": masked_phone,
        "delivery_address": address["formatted_address"] if address else None,
        "ready_for_order": address is not None and not cart["is_empty"],
    }
