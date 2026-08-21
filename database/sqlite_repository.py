"""SQLite concrete implementation of BaseRepository."""

import secrets
from datetime import datetime, timezone
from typing import Any

from database.base_repository import BaseRepository
from database.connection import get_db_connection
from database.repository import normalize_name, transaction
from config import config


class SQLiteRepository(BaseRepository):
    """SQLite repository for local development and unit tests."""

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path

    def _get_conn(self):
        return get_db_connection(self.db_path)

    # ----------------------------------------------------
    # MENU OPERATIONS
    # ----------------------------------------------------
    def search_menu(self, query: str = "") -> list[dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            norm_query = normalize_name(query)

            if not norm_query:
                cursor.execute(
                    """
                    SELECT id, name, category, description, price, stock, available
                    FROM menu
                    WHERE available = 1 AND pending_review = 0 AND price IS NOT NULL
                    ORDER BY category, name;
                    """
                )
            else:
                category_query = norm_query
                if norm_query in ("drink", "drinks"):
                    category_query = "beverages"
                elif norm_query in ("dessert", "desserts", "sweet", "sweets"):
                    category_query = "desserts & sides"

                search_param = f"%{norm_query}%"
                cat_param = f"%{category_query}%"
                cursor.execute(
                    """
                    SELECT id, name, category, description, price, stock, available
                    FROM menu
                    WHERE (normalized_name LIKE ? OR category LIKE ? OR description LIKE ?)
                      AND available = 1
                      AND pending_review = 0
                      AND price IS NOT NULL
                    ORDER BY category, name;
                    """,
                    (search_param, cat_param, search_param),
                )

            rows = cursor.fetchall()
            return [
                {
                    "id": row["id"],
                    "name": row["name"],
                    "category": row["category"],
                    "description": row["description"],
                    "price": round(float(row["price"]), 2),
                    "stock": row["stock"],
                    "available": bool(row["available"]),
                }
                for row in rows
            ]
        finally:
            conn.close()

    def get_menu_item(self, item_id: int) -> dict[str, Any] | None:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, name, normalized_name, category, description, price, stock, available, pending_review
                FROM menu
                WHERE id = ?;
                """,
                (item_id,),
            )
            row = cursor.fetchone()
            if not row:
                return None

            return {
                "id": row["id"],
                "name": row["name"],
                "normalized_name": row["normalized_name"],
                "category": row["category"],
                "description": row["description"],
                "price": round(float(row["price"]), 2) if row["price"] is not None else None,
                "stock": row["stock"],
                "available": bool(row["available"]),
                "pending_review": bool(row["pending_review"]),
            }
        finally:
            conn.close()

    def register_requested_item(
        self, name: str, category: str | None = None
    ) -> dict[str, Any]:
        clean_name = name.strip()
        norm_name = normalize_name(clean_name)
        if not norm_name:
            raise ValueError("Item name cannot be empty.")

        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, request_count FROM requested_items WHERE normalized_name = ?;",
                (norm_name,),
            )
            row = cursor.fetchone()

            if row:
                item_id = row["id"]
                new_count = row["request_count"] + 1
                cursor.execute(
                    """
                    UPDATE requested_items
                    SET request_count = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                    """,
                    (new_count, item_id),
                )
                count = new_count
            else:
                cursor.execute(
                    """
                    INSERT INTO requested_items (name, normalized_name, category, request_count, status)
                    VALUES (?, ?, ?, 1, 'PENDING_REVIEW');
                    """,
                    (clean_name, norm_name, category),
                )
                count = 1

            cursor.execute(
                """
                INSERT INTO menu (name, normalized_name, category, price, stock, available, pending_review, created_by)
                VALUES (?, ?, ?, NULL, 0, 0, 1, 'agent')
                ON CONFLICT(name) DO UPDATE SET
                    pending_review = 1,
                    updated_at = CURRENT_TIMESTAMP;
                """,
                (clean_name, norm_name, category or "General"),
            )

            return {
                "name": clean_name,
                "normalized_name": norm_name,
                "category": category,
                "request_count": count,
                "status": "PENDING_REVIEW",
                "message": f"'{clean_name}' is currently unavailable and has been logged for review.",
            }
        finally:
            conn.close()

    # ----------------------------------------------------
    # CART OPERATIONS
    # ----------------------------------------------------
    def get_or_create_cart(self, session_id: str) -> int:
        if not session_id or not session_id.strip():
            raise ValueError("session_id is required.")

        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO carts (session_id)
                VALUES (?)
                ON CONFLICT(session_id) DO UPDATE SET updated_at = CURRENT_TIMESTAMP;
                """,
                (session_id,),
            )
            cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
            row = cursor.fetchone()
            return row["id"]
        finally:
            conn.close()

    def view_cart(self, session_id: str) -> dict[str, Any]:
        if not session_id or not session_id.strip():
            raise ValueError("session_id is required.")

        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
            cart_row = cursor.fetchone()
            if not cart_row:
                return {
                    "items": [],
                    "total_amount": 0.0,
                    "item_count": 0,
                    "is_empty": True,
                }

            cart_id = cart_row["id"]
            cursor.execute(
                """
                SELECT ci.id AS cart_item_id, ci.menu_item_id, ci.quantity,
                       m.name, m.price, m.stock, m.available, m.pending_review
                FROM cart_items ci
                JOIN menu m ON ci.menu_item_id = m.id
                WHERE ci.cart_id = ?
                ORDER BY ci.id ASC;
                """,
                (cart_id,),
            )
            rows = cursor.fetchall()

            items = []
            total_amount = 0.0
            total_quantity = 0

            for r in rows:
                unit_price = round(float(r["price"]), 2) if r["price"] is not None else 0.0
                qty = r["quantity"]
                subtotal = round(unit_price * qty, 2)
                total_amount += subtotal
                total_quantity += qty

                items.append(
                    {
                        "cart_item_id": r["cart_item_id"],
                        "menu_item_id": r["menu_item_id"],
                        "name": r["name"],
                        "unit_price": unit_price,
                        "quantity": qty,
                        "subtotal": subtotal,
                        "stock": r["stock"],
                        "available": bool(r["available"]) and not bool(r["pending_review"]),
                    }
                )

            total_amount = round(total_amount, 2)
            return {
                "items": items,
                "total_amount": total_amount,
                "item_count": total_quantity,
                "is_empty": len(items) == 0,
            }
        finally:
            conn.close()

    def add_to_cart(
        self, session_id: str, item_id: int, quantity: int = 1
    ) -> dict[str, Any]:
        if quantity <= 0:
            raise ValueError(f"Quantity must be a positive integer, got {quantity}.")

        conn = self._get_conn()
        try:
            with transaction(conn):
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT id, name, price, stock, available, pending_review FROM menu WHERE id = ?;",
                    (item_id,),
                )
                menu_item = cursor.fetchone()

                if not menu_item:
                    raise LookupError(f"Menu item with ID {item_id} not found.")

                if not menu_item["available"] or menu_item["pending_review"] or menu_item["price"] is None:
                    raise ValueError(f"'{menu_item['name']}' is currently unavailable and cannot be added.")

                cursor.execute(
                    """
                    INSERT INTO carts (session_id)
                    VALUES (?)
                    ON CONFLICT(session_id) DO UPDATE SET updated_at = CURRENT_TIMESTAMP;
                    """,
                    (session_id,),
                )
                cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
                cart_id = cursor.fetchone()["id"]

                cursor.execute(
                    "SELECT quantity FROM cart_items WHERE cart_id = ? AND menu_item_id = ?;",
                    (cart_id, item_id),
                )
                existing_item = cursor.fetchone()
                current_cart_qty = existing_item["quantity"] if existing_item else 0
                new_total_qty = current_cart_qty + quantity

                if new_total_qty > menu_item["stock"]:
                    raise ValueError(
                        f"Insufficient stock for '{menu_item['name']}'. "
                        f"Available: {menu_item['stock']}, Requested total: {new_total_qty}."
                    )

                cursor.execute(
                    """
                    INSERT INTO cart_items (cart_id, menu_item_id, quantity)
                    VALUES (?, ?, ?)
                    ON CONFLICT(cart_id, menu_item_id) DO UPDATE SET
                        quantity = quantity + excluded.quantity;
                    """,
                    (cart_id, item_id, quantity),
                )
                cursor.close()

            return self.view_cart(session_id)
        finally:
            conn.close()

    def update_cart(
        self, session_id: str, item_id: int, quantity: int
    ) -> dict[str, Any]:
        if quantity <= 0:
            return self.remove_from_cart(session_id, item_id)

        conn = self._get_conn()
        try:
            with transaction(conn):
                cursor = conn.cursor()
                cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
                cart_row = cursor.fetchone()
                if not cart_row:
                    raise LookupError("Cart is empty.")

                cart_id = cart_row["id"]
                cursor.execute(
                    "SELECT id FROM cart_items WHERE cart_id = ? AND menu_item_id = ?;",
                    (cart_id, item_id),
                )
                if not cursor.fetchone():
                    raise LookupError(f"Item with ID {item_id} is not in the cart.")

                cursor.execute(
                    "SELECT name, stock, available, pending_review FROM menu WHERE id = ?;",
                    (item_id,),
                )
                menu_item = cursor.fetchone()
                if not menu_item or not menu_item["available"] or menu_item["pending_review"]:
                    raise ValueError("Item is unavailable.")

                if quantity > menu_item["stock"]:
                    raise ValueError(
                        f"Insufficient stock for '{menu_item['name']}'. "
                        f"Available: {menu_item['stock']}, Requested: {quantity}."
                    )

                cursor.execute(
                    "UPDATE cart_items SET quantity = ? WHERE cart_id = ? AND menu_item_id = ?;",
                    (quantity, cart_id, item_id),
                )
                cursor.close()

            return self.view_cart(session_id)
        finally:
            conn.close()

    def remove_from_cart(self, session_id: str, item_id: int) -> dict[str, Any]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
            cart_row = cursor.fetchone()
            if cart_row:
                cart_id = cart_row["id"]
                cursor.execute(
                    "DELETE FROM cart_items WHERE cart_id = ? AND menu_item_id = ?;",
                    (cart_id, item_id),
                )
            cursor.close()
            return self.view_cart(session_id)
        finally:
            conn.close()

    def clear_cart(self, session_id: str) -> dict[str, Any]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
            cart_row = cursor.fetchone()
            if cart_row:
                cart_id = cart_row["id"]
                cursor.execute("DELETE FROM cart_items WHERE cart_id = ?;", (cart_id,))
            cursor.close()
            return {
                "items": [],
                "total_amount": 0.0,
                "item_count": 0,
                "is_empty": True,
            }
        finally:
            conn.close()

    # ----------------------------------------------------
    # ADDRESS OPERATIONS
    # ----------------------------------------------------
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
        from services.address_service import validate_phone, validate_pincode

        name = recipient_name.strip()
        line = address_line.strip()
        city_clean = city.strip()
        state_clean = state.strip()
        valid_phone = validate_phone(phone_number)
        valid_pincode = validate_pincode(pincode)

        conn = self._get_conn()
        try:
            with transaction(conn):
                cursor = conn.cursor()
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
                        label.strip() if label else "Home",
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

            return self.get_address_by_id(session_id, address_id)
        finally:
            conn.close()

    def get_address_by_id(
        self, session_id: str, address_id: int
    ) -> dict[str, Any] | None:
        conn = self._get_conn()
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

    def list_saved_addresses(self, session_id: str) -> list[dict[str, Any]]:
        conn = self._get_conn()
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

    def get_default_address(self, session_id: str) -> dict[str, Any] | None:
        addresses = self.list_saved_addresses(session_id)
        if not addresses:
            return None
        for addr in addresses:
            if addr["is_default"]:
                return addr
        return addresses[0]

    def set_default_address(
        self, session_id: str, address_id: int
    ) -> dict[str, Any]:
        conn = self._get_conn()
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

            return self.get_address_by_id(session_id, address_id)
        finally:
            conn.close()

    # ----------------------------------------------------
    # ORDER & AUDIT OPERATIONS
    # ----------------------------------------------------
    def place_order(
        self,
        session_id: str,
        payment_method: str,
        recipient_name: str,
        phone_number: str,
        delivery_address: str,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        conn = self._get_conn()
        try:
            with transaction(conn):
                cursor = conn.cursor()

                # Check idempotency key
                if idempotency_key:
                    cursor.execute(
                        "SELECT order_id, session_id FROM orders WHERE idempotency_key = ?;",
                        (idempotency_key,),
                    )
                    existing = cursor.fetchone()
                    if existing:
                        cursor.close()
                        return self.track_order(existing["session_id"], existing["order_id"])

                # Fetch cart
                cursor.execute("SELECT id FROM carts WHERE session_id = ?;", (session_id,))
                cart_row = cursor.fetchone()
                if not cart_row:
                    raise ValueError("Cart is empty.")

                cart_id = cart_row["id"]
                cursor.execute(
                    """
                    SELECT ci.menu_item_id, ci.quantity, m.name, m.price, m.stock, m.available, m.pending_review
                    FROM cart_items ci
                    JOIN menu m ON ci.menu_item_id = m.id
                    WHERE ci.cart_id = ?;
                    """,
                    (cart_id,),
                )
                cart_items = cursor.fetchall()

                if not cart_items:
                    raise ValueError("Cart is empty.")

                total_amount = 0.0
                order_items_to_insert = []

                for item in cart_items:
                    if not item["available"] or item["pending_review"] or item["price"] is None:
                        raise ValueError(f"Item '{item['name']}' is no longer available.")
                    if item["quantity"] > item["stock"]:
                        raise ValueError(
                            f"Insufficient stock for '{item['name']}'. "
                            f"Available: {item['stock']}, in cart: {item['quantity']}."
                        )

                    unit_price = round(float(item["price"]), 2)
                    subtotal = round(unit_price * item["quantity"], 2)
                    total_amount += subtotal

                    order_items_to_insert.append(
                        {
                            "menu_item_id": item["menu_item_id"],
                            "name": item["name"],
                            "quantity": item["quantity"],
                            "unit_price": unit_price,
                            "subtotal": subtotal,
                        }
                    )

                total_amount = round(total_amount, 2)
                date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
                order_id = f"ORD-{date_str}-{secrets.token_hex(2).upper()}"
                status = "CONFIRMED"

                cursor.execute(
                    """
                    INSERT INTO orders (
                        order_id, idempotency_key, session_id, total_amount, payment_method,
                        recipient_name, phone_number, delivery_address, status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        order_id,
                        idempotency_key,
                        session_id,
                        total_amount,
                        payment_method.strip(),
                        recipient_name.strip(),
                        phone_number.strip(),
                        delivery_address.strip(),
                        status,
                    ),
                )
                order_pk = cursor.lastrowid

                for oi in order_items_to_insert:
                    cursor.execute(
                        """
                        INSERT INTO order_items (
                            order_id, menu_item_id, item_name, quantity, unit_price, subtotal
                        )
                        VALUES (?, ?, ?, ?, ?, ?);
                        """,
                        (
                            order_pk,
                            oi["menu_item_id"],
                            oi["name"],
                            oi["quantity"],
                            oi["unit_price"],
                            oi["subtotal"],
                        ),
                    )
                    cursor.execute(
                        "UPDATE menu SET stock = stock - ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
                        (oi["quantity"], oi["menu_item_id"]),
                    )

                # Record status history audit
                cursor.execute(
                    """
                    INSERT INTO order_status_history (order_id, status, changed_by, metadata)
                    VALUES (?, ?, 'system', 'Order created and stock reserved');
                    """,
                    (order_pk, status),
                )

                # Clear cart
                cursor.execute("DELETE FROM cart_items WHERE cart_id = ?;", (cart_id,))
                cursor.close()

            return {
                "order_id": order_id,
                "session_id": session_id,
                "idempotency_key": idempotency_key,
                "status": status,
                "total_amount": total_amount,
                "currency_symbol": config.CURRENCY_SYMBOL,
                "payment_method": payment_method,
                "recipient_name": recipient_name,
                "phone_number": phone_number,
                "delivery_address": delivery_address,
                "items": order_items_to_insert,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        finally:
            conn.close()

    def track_order(
        self, session_id: str, order_id: str | None = None
    ) -> dict[str, Any]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            if order_id and order_id.strip():
                cursor.execute(
                    """
                    SELECT id, order_id, idempotency_key, session_id, total_amount, payment_method,
                           recipient_name, phone_number, delivery_address, status, created_at, updated_at
                    FROM orders
                    WHERE order_id = ? AND session_id = ?;
                    """,
                    (order_id.strip(), session_id),
                )
            else:
                cursor.execute(
                    """
                    SELECT id, order_id, idempotency_key, session_id, total_amount, payment_method,
                           recipient_name, phone_number, delivery_address, status, created_at, updated_at
                    FROM orders
                    WHERE session_id = ?
                    ORDER BY id DESC LIMIT 1;
                    """,
                    (session_id,),
                )

            row = cursor.fetchone()
            if not row:
                if order_id:
                    raise LookupError(f"Order '{order_id}' was not found for your session.")
                else:
                    raise LookupError("You have no past orders in this session.")

            order_pk = row["id"]
            cursor.execute(
                """
                SELECT menu_item_id, item_name, quantity, unit_price, subtotal
                FROM order_items
                WHERE order_id = ?
                ORDER BY id ASC;
                """,
                (order_pk,),
            )
            items_rows = cursor.fetchall()
            cursor.close()

            items = [
                {
                    "menu_item_id": ir["menu_item_id"],
                    "name": ir["item_name"],
                    "quantity": ir["quantity"],
                    "unit_price": round(float(ir["unit_price"]), 2),
                    "subtotal": round(float(ir["subtotal"]), 2),
                }
                for ir in items_rows
            ]

            return {
                "order_id": row["order_id"],
                "idempotency_key": row["idempotency_key"],
                "session_id": row["session_id"],
                "status": row["status"],
                "total_amount": round(float(row["total_amount"]), 2),
                "currency_symbol": config.CURRENCY_SYMBOL,
                "payment_method": row["payment_method"],
                "recipient_name": row["recipient_name"],
                "phone_number": row["phone_number"],
                "delivery_address": row["delivery_address"],
                "items": items,
                "created_at": str(row["created_at"]),
                "updated_at": str(row["updated_at"]),
            }
        finally:
            conn.close()

    def cancel_order(
        self,
        session_id: str,
        order_id: str,
        cancellable_statuses: list[str] | None = None,
    ) -> dict[str, Any]:
        allowed_statuses = (
            cancellable_statuses
            if cancellable_statuses is not None
            else config.CANCELLABLE_STATUSES
        )

        conn = self._get_conn()
        try:
            with transaction(conn):
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT id, order_id, session_id, status FROM orders WHERE order_id = ? AND session_id = ?;",
                    (order_id.strip(), session_id),
                )
                order_row = cursor.fetchone()
                if not order_row:
                    raise LookupError(f"Order '{order_id}' was not found for your session.")

                current_status = order_row["status"].upper()
                if current_status not in [s.upper() for s in allowed_statuses]:
                    raise ValueError(
                        f"Order '{order_id}' cannot be cancelled because its current status is '{current_status}'. "
                        f"Only orders with status {allowed_statuses} can be cancelled."
                    )

                order_pk = order_row["id"]
                cursor.execute(
                    "SELECT menu_item_id, quantity FROM order_items WHERE order_id = ?;",
                    (order_pk,),
                )
                items = cursor.fetchall()

                for itm in items:
                    cursor.execute(
                        "UPDATE menu SET stock = stock + ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
                        (itm["quantity"], itm["menu_item_id"]),
                    )

                cursor.execute(
                    "UPDATE orders SET status = 'CANCELLED', updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
                    (order_pk,),
                )

                # Record status history
                cursor.execute(
                    """
                    INSERT INTO order_status_history (order_id, status, changed_by, metadata)
                    VALUES (?, 'CANCELLED', 'customer', 'Cancelled by customer; stock restored');
                    """,
                    (order_pk,),
                )
                cursor.close()

            return {
                "order_id": order_id,
                "previous_status": current_status,
                "new_status": "CANCELLED",
                "message": f"Order {order_id} has been successfully cancelled and refunded to inventory.",
            }
        finally:
            conn.close()

    def get_order_status_history(self, order_id: str) -> list[dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT h.id, h.status, h.changed_at, h.changed_by, h.metadata
                FROM order_status_history h
                JOIN orders o ON h.order_id = o.id
                WHERE o.order_id = ?
                ORDER BY h.id ASC;
                """,
                (order_id,),
            )
            rows = cursor.fetchall()
            return [
                {
                    "id": r["id"],
                    "status": r["status"],
                    "changed_at": str(r["changed_at"]),
                    "changed_by": r["changed_by"],
                    "metadata": r["metadata"],
                }
                for r in rows
            ]
        finally:
            conn.close()
