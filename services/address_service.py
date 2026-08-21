"""Address service for validating, saving, listing, and managing delivery addresses."""

import re
from database.connection import get_db_connection
from database.repository import transaction


def validate_phone(phone: str) -> str:
    """Validates and standardizes a phone number."""
    cleaned = re.sub(r"[\s\-\(\)\+]", "", phone.strip())
    if not cleaned.isdigit() or len(cleaned) < 10 or len(cleaned) > 15:
        raise ValueError(
            f"Invalid phone number '{phone}'. Must contain 10-15 digits."
        )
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
) -> dict:
    """Validates and saves a new address for the session."""
    if not session_id or not session_id.strip():
        raise ValueError("session_id is required.")

    name = recipient_name.strip()
    if not name:
        raise ValueError("Recipient name is required.")

    line = address_line.strip()
    if not line:
        raise ValueError("Address line is required.")

    city_clean = city.strip()
    if not city_clean:
        raise ValueError("City is required.")

    state_clean = state.strip()
    if not state_clean:
        raise ValueError("State is required.")

    valid_phone = validate_phone(phone_number)
    valid_pincode = validate_pincode(pincode)

    conn = get_db_connection(db_path)
    try:
        with transaction(conn):
            cursor = conn.cursor()

            # Check if this is the first address for the session
            cursor.execute(
                "SELECT COUNT(*) AS cnt FROM addresses WHERE session_id = ?;",
                (session_id,),
            )
            count = cursor.fetchone()["cnt"]

            should_be_default = is_default or (count == 0)

            if should_be_default:
                cursor.execute(
                    "UPDATE addresses SET is_default = 0 WHERE session_id = ?;",
                    (session_id,),
                )

            cursor.execute(
                """
                INSERT INTO addresses (
                    session_id, label, recipient_name, phone_number,
                    address_line, city, state, pincode, is_default
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    session_id,
                    label.strip() if label else None,
                    name,
                    valid_phone,
                    line,
                    city_clean,
                    state_clean,
                    valid_pincode,
                    1 if should_be_default else 0,
                ),
            )
            address_id = cursor.lastrowid
            cursor.close()

        return get_address_by_id(session_id, address_id, db_path=db_path)
    finally:
        conn.close()


def get_address_by_id(
    session_id: str, address_id: int, db_path: str | None = None
) -> dict | None:
    """Fetches an address by ID ensuring it belongs to the session."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, session_id, label, recipient_name, phone_number,
                   address_line, city, state, pincode, is_default, created_at
            FROM addresses
            WHERE id = ? AND session_id = ?;
            """,
            (address_id, session_id),
        )
        row = cursor.fetchone()
        if not row:
            return None

        return {
            "id": row["id"],
            "session_id": row["session_id"],
            "label": row["label"],
            "recipient_name": row["recipient_name"],
            "phone_number": row["phone_number"],
            "address_line": row["address_line"],
            "city": row["city"],
            "state": row["state"],
            "pincode": row["pincode"],
            "is_default": bool(row["is_default"]),
            "formatted_address": f"{row['address_line']}, {row['city']}, {row['state']} - {row['pincode']}",
            "created_at": str(row["created_at"]),
        }
    finally:
        conn.close()


def list_saved_addresses(session_id: str, db_path: str | None = None) -> list[dict]:
    """Lists all saved addresses for the session, defaults first."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, session_id, label, recipient_name, phone_number,
                   address_line, city, state, pincode, is_default, created_at
            FROM addresses
            WHERE session_id = ?
            ORDER BY is_default DESC, id DESC;
            """,
            (session_id,),
        )
        rows = cursor.fetchall()
        return [
            {
                "id": r["id"],
                "session_id": r["session_id"],
                "label": r["label"],
                "recipient_name": r["recipient_name"],
                "phone_number": r["phone_number"],
                "address_line": r["address_line"],
                "city": r["city"],
                "state": r["state"],
                "pincode": r["pincode"],
                "is_default": bool(r["is_default"]),
                "formatted_address": f"{r['address_line']}, {r['city']}, {r['state']} - {r['pincode']}",
                "created_at": str(r["created_at"]),
            }
            for r in rows
        ]
    finally:
        conn.close()


def get_default_address(session_id: str, db_path: str | None = None) -> dict | None:
    """Retrieves the default delivery address for a session."""
    addresses = list_saved_addresses(session_id, db_path=db_path)
    if not addresses:
        return None
    for addr in addresses:
        if addr["is_default"]:
            return addr
    return addresses[0]


def set_default_address(
    session_id: str, address_id: int, db_path: str | None = None
) -> dict:
    """Sets a specific address as default for the session."""
    conn = get_db_connection(db_path)
    try:
        with transaction(conn):
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id FROM addresses WHERE id = ? AND session_id = ?;",
                (address_id, session_id),
            )
            if not cursor.fetchone():
                raise LookupError(f"Address with ID {address_id} not found.")

            cursor.execute(
                "UPDATE addresses SET is_default = 0 WHERE session_id = ?;",
                (session_id,),
            )
            cursor.execute(
                "UPDATE addresses SET is_default = 1 WHERE id = ? AND session_id = ?;",
                (address_id, session_id),
            )
            cursor.close()

        return get_address_by_id(session_id, address_id, db_path=db_path)
    finally:
        conn.close()
