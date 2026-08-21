"""Address service for validating, saving, listing, and managing delivery addresses."""

import re
from typing import Any
from database.factory import get_repository


def validate_phone(phone: str) -> str:
    """Validates and standardizes a phone number."""
    cleaned = re.sub(r"[\s\-\(\)\+]", "", phone.strip())
    if not cleaned.isdigit() or len(cleaned) < 10 or len(cleaned) > 15:
        raise ValueError(f"Invalid phone number '{phone}'. Must contain 10-15 digits.")
    return cleaned


def validate_pincode(pincode: str) -> str:
    """Validates postal code format."""
    cleaned = pincode.strip()
    if not re.match(r"^[0-9]{6}$", cleaned) and not re.match(r"^[0-9A-Za-z\s\-]{3,10}$", cleaned):
        raise ValueError(f"Invalid postal code / pincode '{pincode}'.")
    return cleaned


def save_address(
    session_id: str,
    recipient_name: str,
    phone_number: str,
    address_line: str,
    city: str,
    state: str,
    pincode: str,
    label: str | None = None,
    is_default: bool = False,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Validates and saves a new address for the session."""
    repo = get_repository(db_path=db_path)
    return repo.save_address(
        session_id=session_id,
        recipient_name=recipient_name,
        phone_number=phone_number,
        address_line=address_line,
        city=city,
        state=state,
        pincode=pincode,
        label=label,
        is_default=is_default,
    )


def get_address_by_id(
    session_id: str, address_id: int, db_path: str | None = None
) -> dict[str, Any] | None:
    """Fetches an address by ID ensuring it belongs to the session."""
    repo = get_repository(db_path=db_path)
    return repo.get_address_by_id(session_id=session_id, address_id=address_id)


def list_saved_addresses(
    session_id: str, db_path: str | None = None
) -> list[dict[str, Any]]:
    """Lists all saved addresses for the session."""
    repo = get_repository(db_path=db_path)
    return repo.list_saved_addresses(session_id=session_id)


def get_default_address(
    session_id: str, db_path: str | None = None
) -> dict[str, Any] | None:
    """Retrieves the default delivery address for a session."""
    repo = get_repository(db_path=db_path)
    return repo.get_default_address(session_id=session_id)


def set_default_address(
    session_id: str, address_id: int, db_path: str | None = None
) -> dict[str, Any]:
    """Sets a specific address as default for the session."""
    repo = get_repository(db_path=db_path)
    return repo.set_default_address(session_id=session_id, address_id=address_id)
